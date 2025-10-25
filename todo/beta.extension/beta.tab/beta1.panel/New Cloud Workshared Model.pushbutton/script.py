# -*- coding: utf-8 -*-
"""
New Cloud Workshared Model
=================================
Implements the intent described in the bundle.yaml tooltip:
    - Prompts for:
        * Revit template (.rte)
        * Optional project info JSON file (keys like project_name, project_number, client_name, address, status, issue_date)
        * Destination (Cloud BIM 360 / ACC) or Local
        * If Cloud: select project, enter model name (and optionally folder)
        * If Local: central model save location (.rvt)
    - Creates new model from template
    - Applies Project Information parameters from JSON
    - Enables Worksharing
    - Saves as cloud central model or local central model

NOTES / LIMITATIONS:
    * Requires Revit 2021+.
    * Cloud model APIs differ slightly between Revit releases; robust try/except guards included.
    * Folder selection for cloud save is simplified: uses the project's root folder if detailed folder APIs are unavailable.
    * If a parameter mapping is not found, script attempts name-based matching.
    * This code is safe to adapt; additional validation or logging can be added per org standards.

Sample project info JSON:
{
    "ProjectInfo": {
        "project_name": "Sample Building",
        "project_number": "29-0866",
        "client_name": "Acme Corp",
        "address": "123 Main St, City, ST",
        "status": "Design Development",
        "issue_date": "2025-09-30",
        "organization_name": "JPC Architects, LLC",
        "organization_desc": "Architecture and Design"
    }
}

"""

# NOTE: IronPython/pyRevit does not support 'from __future__ import annotations'.
# Avoid function/type annotations in this script to maintain compatibility.

import json
import io
import traceback
import datetime
import os

from pyrevit import forms, revit, script
from System import Guid

from Autodesk.Revit.DB import (
    Transaction, BuiltInParameter, SaveAsOptions, WorksharingSaveAsOptions,
    FailureHandlingOptions, IFailuresPreprocessor, FailureProcessingResult
)

# Revit Cloud model types (placeholder for future cloud-specific API use). Removed direct import
# of CloudModelPath to avoid unused-import lint; dynamic attribute lookups used instead.

# ----------------------------------------------------------------------------------
# Configuration / Constants
# ----------------------------------------------------------------------------------

DEFAULT_TEMPLATE_PATH = r"H:\Revit Library\20_Revit_Project_Templates\JPC-2025TEMPLATE.rte"

# Target cloud folder path relative to project root (case-insensitive compare on names)
TARGET_CLOUD_FOLDER_PATH = ["Project Files", "Architectural"]

# Naming pattern: JPC_<Client>-<ProjectOrBuilding>-<Scope>_RVT<yy>.rvt
# Where <Scope> is one of: TI | A | TI+A (user-chosen)
# If client or project/building names contain spaces or special chars, they are sanitized to alphanumerics + underscores.


__author__ = 'Antonio Norsworthy: JPC Architects, LLC'
output = script.get_output()


# ----------------------------------------------------------------------------------
# Utility & Support
# ----------------------------------------------------------------------------------

def _safe_bip(attr_name):
    """Return BuiltInParameter value if present on this Revit version, else None.

    Some project information built-ins don't exist on older Revit versions (e.g., PROJECT_CLIENT_NAME).
    """
    try:
        return getattr(BuiltInParameter, attr_name)
    except Exception:  # AttributeError or IronPython binding differences
        return None


ParamMapping = {
    "project_name": _safe_bip('PROJECT_NAME'),
    "project_number": _safe_bip('PROJECT_NUMBER'),
    "client_name": _safe_bip('PROJECT_CLIENT_NAME'),
    "address": _safe_bip('PROJECT_ADDRESS'),
    "status": _safe_bip('PROJECT_STATUS'),
    "issue_date": _safe_bip('PROJECT_ISSUE_DATE'),
    "organization_name": _safe_bip('PROJECT_ORGANIZATION_NAME'),
    "organization_desc": _safe_bip('PROJECT_ORGANIZATION_DESC'),
}


class SilentFailureProcessor(IFailuresPreprocessor):
    """Suppress certain benign warnings during initial save (optional)."""
    def PreprocessFailures(self, _failuresAccessor):  # noqa: N802 (API signature)  # noqa: ARG002
        return FailureProcessingResult.Continue


def _load_project_info(json_path):
    if not json_path:
        return {}
    try:
        # IronPython's built-in open() does not support 'encoding'. Use io.open for Py2 compatibility.
        with io.open(json_path, 'r', encoding='utf-8') as fp:
            data = json.load(fp)
        if not isinstance(data, dict):
            raise ValueError("Project info JSON root must be an object/dict.")
        return data
    except (IOError, ValueError) as ex:  # Specific expected failures
        forms.alert("Failed to parse project info JSON: {}".format(ex), exitscript=False)
        return {}


def _set_project_info(doc, info_dict):
    if not info_dict:
        return []
    applied = []
    failed = []
    pi = doc.ProjectInformation
    for key, val in info_dict.items():
        if val is None:
            continue
        bip = ParamMapping.get(key.lower())
        param_obj = None
        if bip:
            param_obj = pi.get_Parameter(bip)
        # Fallback: attempt by def name (case-insensitive approximate)
        if not param_obj:
            for p in pi.Parameters:
                # Broad guard: Revit parameters can throw on some access edge cases
                try:
                    if p.Definition and p.Definition.Name.replace(' ', '').lower() == key.replace('_', '').lower():
                        param_obj = p
                        break
                except Exception:  # noqa: BLE001
                    continue
        if param_obj and not param_obj.IsReadOnly:
            try:
                if param_obj.StorageType.ToString() == 'String':
                    param_obj.Set(str(val))
                else:
                    # Fallback: coerce everything to string for initial population
                    param_obj.Set(str(val))
                applied.append(key)
            except Exception:  # noqa: BLE001 - varied API exceptions
                failed.append(key)
        else:
            failed.append(key)
    return applied, failed


def _enable_worksharing(doc):
    try:
        # Provide default central model + workset names
        doc.EnableWorksharing("Shared Levels and Grids", "Workset1")
        return True, None
    except Exception as ex:  # noqa: BLE001
        return False, ex


def _select_cloud_project(app):
    """Return (project, folderGuid) tuple or (None, None) if cancelled.
    Tries Application.GetCloudModelProjects; if unavailable, prompt user for GUIDs.

    For manual mode, only Project GUID is required. Folder GUID is optional; if omitted,
    the save routine will attempt an overload that defaults to the root folder.
    """
    get_projects = getattr(app, 'GetCloudModelProjects', None)
    if not get_projects:
        # Manual fallback: ask user for Project GUID (and optional Folder GUID)
        proj_str = forms.ask_for_string(default='', prompt='Enter ACC/BIM 360 Project GUID', title='Cloud Project (Manual)')
        if not proj_str:
            return None, None
        try:
            project_guid = Guid(proj_str)
        except Exception:
            forms.alert('Invalid Project GUID format. Aborting.')
            return None, None
        folder_str = forms.ask_for_string(default='', prompt='Enter Folder GUID (optional; leave blank for project root)', title='Cloud Folder (Optional)')
        try:
            folder_guid = Guid(folder_str) if folder_str else None
        except Exception:
            forms.alert('Invalid Folder GUID format. Aborting.')
            return None, None

        # Build a tiny stub with expected attributes for downstream usage
        class _StubProj(object):
            pass
        stub = _StubProj()
        stub.ProjectGuid = project_guid
        stub.ProjectName = 'Manual Project GUID'
        # RootFolderGuid not known in manual mode
        return stub, folder_guid
    try:
        projects = list(get_projects())
    except Exception as ex:  # noqa: BLE001
        forms.alert("Failed to enumerate cloud projects: {}".format(ex))
        return None, None
    if not projects:
        forms.alert("No cloud projects found or access denied.")
        return None, None
    # Build selection list
    items = ["{} | {}".format(p.ProjectName, p.ProjectGuid) for p in projects]
    picked = forms.SelectFromList.show(items, title="Select Cloud Project", multiselect=False)
    if not picked:
        return None, None
    # Map back
    idx = items.index(picked)
    project = projects[idx]
    # Folder selection simplified - try root
    folder_guid = getattr(project, 'RootFolderGuid', None) or getattr(project, 'ProjectGuid', None)
    return project, folder_guid


def _save_as_cloud(doc, project, folder_guid, model_name):
    """Initial cloud save (non-workshared yet).

    Tries (projectGuid, folderGuid, modelName) signature first; if not supported, falls back
    to (projectGuid, modelName) which defaults to project root when available.
    """
    try:
        method = getattr(doc, 'SaveAsCloudModel', None)
        if not method:
            raise NotImplementedError('SaveAsCloudModel API not found on this Revit version.')
        try:
            # Prefer 3-arg overload when we have a folder GUID
            if folder_guid is not None:
                method(project.ProjectGuid, folder_guid, model_name)
            else:
                # Try 2-arg overload (projectGuid, modelName)
                method(project.ProjectGuid, model_name)
        except TypeError:
            # Fallback signature differences
            method(project.ProjectGuid, model_name)
        return True, None
    except Exception as ex:  # noqa: BLE001
        return False, ex

def _resave_cloud_as_workshared(doc):
    """Enable worksharing AFTER initial cloud save per revised requirement, then resave.

    Note: Typical workflow often enables worksharing before/with initial cloud save. User
    has requested order: save cloud model first, then enable worksharing. We attempt this
    by enabling worksharing and performing a standard Save (which updates the cloud model).
    """
    ok, err = _enable_worksharing(doc)
    if not ok:
        return False, err
    try:
        # Try to suppress benign warnings
        try:
            fh = doc.GetFailureHandlingOptions()
            fh.SetFailuresPreprocessor(SilentFailureProcessor())
            doc.SetFailureHandlingOptions(fh)
        except Exception:  # noqa: BLE001
            pass
        doc.Save()  # Persist worksharing state back to cloud
        return True, None
    except Exception as ex:  # noqa: BLE001
        return False, ex


def _find_folder_guid_for_path(project, path_segments):
    """Attempt to locate nested folder GUID following the given path segments.

    Fallback: returns project's RootFolderGuid (or ProjectGuid) if traversal unsupported.
    This uses reflective attribute access since folder APIs vary across versions.
    """
    if not path_segments:
        return getattr(project, 'RootFolderGuid', None) or getattr(project, 'ProjectGuid', None)

    # Gather a folder listing function/collection if available
    # Hypothetical attributes explored in order:
    candidate_attrs = [
        'GetProjectFolders',  # method returning iterable of folder objects
        'Folders',            # property/collection
        'GetFolders',         # method
    ]
    folders_source = None
    for attr in candidate_attrs:
        folders_source = getattr(project, attr, None)
        if folders_source:
            break
    if not folders_source:
        return getattr(project, 'RootFolderGuid', None) or getattr(project, 'ProjectGuid', None)

    # Normalize retrieval to list of folder objects with Name / Guid & maybe Children
    try:
        if callable(folders_source):
            top_folders = list(folders_source())
        else:
            top_folders = list(folders_source)
    except Exception:  # noqa: BLE001
        return getattr(project, 'RootFolderGuid', None) or getattr(project, 'ProjectGuid', None)

    def match_name(a, b):
        return (a or '').strip().lower() == (b or '').strip().lower()

    current_level = top_folders
    found_guid = None
    for seg in path_segments:
        next_obj = None
        for f in current_level:
            try:
                if match_name(getattr(f, 'Name', None), seg):
                    next_obj = f
                    break
            except Exception:  # noqa: BLE001
                continue
        if not next_obj:
            found_guid = None
            break
        found_guid = getattr(next_obj, 'FolderGuid', None) or getattr(next_obj, 'Guid', None)
        # Descend if children are available
        children = getattr(next_obj, 'Children', None) or getattr(next_obj, 'SubFolders', None)
        if children:
            try:
                current_level = list(children)
            except Exception:  # noqa: BLE001
                break
        else:
            current_level = []
    return found_guid or getattr(project, 'RootFolderGuid', None) or getattr(project, 'ProjectGuid', None)


def _sanitize_name(raw):
    if not raw:
        return 'NA'
    # Keep alphanumerics; replace others with underscore; collapse repeats
    cleaned = []
    prev_us = False
    for ch in raw:
        if ch.isalnum():
            cleaned.append(ch)
            prev_us = False
        else:
            if not prev_us:
                cleaned.append('_')
                prev_us = True
    name = ''.join(cleaned).strip('_')
    return name or 'NA'


def _build_model_name(info_dict):
    client = info_dict.get('client_name') or info_dict.get('client') or 'Client'
    project_or_building_options = []
    if info_dict.get('project_name'):
        project_or_building_options.append(('Project Name', info_dict['project_name']))
    if info_dict.get('building_name'):
        project_or_building_options.append(('Building Name', info_dict['building_name']))
    if not project_or_building_options:
        project_or_building_options.append(('Project Name', 'Project'))

    if len(project_or_building_options) == 1:
        chosen_label, chosen_value = project_or_building_options[0]
    else:
        picked = forms.SelectFromList.show(
            [lbl for lbl, _ in project_or_building_options],
            title='Select Name Source (Project or Building)', multiselect=False
        )
        if not picked:
            chosen_label, chosen_value = project_or_building_options[0]
        else:
            for lbl, val in project_or_building_options:
                if lbl == picked:
                    chosen_label, chosen_value = lbl, val
                    break

    scope_choice = forms.CommandSwitchWindow.show(['TI', 'A', 'TI+A'], message='Select scope designator')
    if not scope_choice:
        scope_choice = 'A'

    yy = datetime.datetime.now().strftime('%y')

    client_s = _sanitize_name(client)
    chosen_s = _sanitize_name(chosen_value)
    scope_s = _sanitize_name(scope_choice)

    filename = 'JPC_{0}-{1}-{2}_RVT{3}'.format(client_s, chosen_s, scope_s, yy)
    return filename


def main():  # noqa: C901
    app = revit.doc.Application

    # Template path (use default; allow fallback to picker if missing)
    template_path = DEFAULT_TEMPLATE_PATH
    if not os.path.exists(template_path):
        template_path = forms.pick_file(file_ext='rte', title='Select Revit Template (.rte)')
        if not template_path:
            forms.alert('Template selection cancelled. Aborting.')
            return

    # Optional project info JSON
    project_info_path = forms.pick_file(file_ext='json', title='Select Project Info JSON (Optional)')
    info = _load_project_info(project_info_path)

    # Always Cloud per revised requirement
    cloud_project, _ = _select_cloud_project(app)
    if not cloud_project:
        return

    # Attempt to resolve Architectural folder if none provided by manual mode
    folder_guid = folder_guid or _find_folder_guid_for_path(cloud_project, TARGET_CLOUD_FOLDER_PATH)
    if folder_guid == getattr(cloud_project, 'ProjectGuid', None):
        output.print_md('*Could not locate Architectural folder; using project root.*')

    # Create the project document
    output.print_md('### Creating model from template')
    try:
        new_doc = app.NewProjectDocument(template_path)
    except Exception as ex:  # noqa: BLE001
        forms.alert('Failed to create document from template: {}'.format(ex))
        return

    # Build model name using naming rules
    model_name = _build_model_name(info)

    # Initial cloud save (non-workshared yet)
    output.print_md('### Initial Cloud Save (pre-worksharing)')
    success, err = _save_as_cloud(new_doc, cloud_project, folder_guid, model_name)
    if not success:
        forms.alert('Initial cloud save failed: {}\nAborting.'.format(err))
        return
    output.print_md('**Cloud model created (initial):** {} ({})'.format(model_name, cloud_project.ProjectName))

    # Apply project info AFTER initial save (still valid) then enable worksharing and re-save
    applied = []
    failed = []
    with revit.Transaction('Apply Project Information (Post-Initial Save)'):
        if info:
            applied, failed = _set_project_info(new_doc, info)
    if applied:
        output.print_md('*Applied project info fields:* {}'.format(', '.join(applied)))
    if failed:
        output.print_md('*Skipped/unmapped fields:* {}'.format(', '.join(failed)))

    output.print_md('### Enabling Worksharing & Resaving')
    ws_ok, ws_err = _resave_cloud_as_workshared(new_doc)
    if not ws_ok:
        forms.alert('Failed to enable worksharing after initial save: {}'.format(ws_err))
        output.print_md('**Model remains non-workshared.**')
    else:
        output.print_md('**Worksharing enabled and saved back to cloud.**')

    output.print_md('---')
    output.print_md('Process complete.')


if __name__ == '__main__':
    try:
        main()
    except Exception:  # noqa: BLE001
        output.print_md('### Unhandled Error')
        output.print_code(traceback.format_exc())
        forms.alert('An unexpected error occurred. See output panel for traceback.', exitscript=False)

