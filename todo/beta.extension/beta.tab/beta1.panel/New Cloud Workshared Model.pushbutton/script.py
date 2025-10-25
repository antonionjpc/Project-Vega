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
        "project_folder_GUID": "xZ-cVwPJS86SJ4E7GGzvEg",        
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
import re
import base64
import traceback
import datetime
import os

from pyrevit import forms, revit, script
from System import Guid, Byte
from System import Array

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


def _decode_folder_token_to_guid(token):
    """Try to convert a folder token like 'xZ-cVwPJS86SJ4E7GGzvEg' to a System.Guid.

    This treats the token as base64url encoding of 16 bytes. Returns Guid or None.
    """
    if not token:
        return None
    try:
        b64 = token.replace('-', '+').replace('_', '/')
        pad = (4 - (len(b64) % 4)) % 4
        b64 += '=' * pad
        raw = bytearray(base64.b64decode(b64))
        # Try constructing Guid from bytes directly; if not, build a .NET byte[]
        try:
            return Guid(bytes(raw))
        except Exception:
            try:
                net_bytes = Array[Byte](list(raw))
                return Guid(net_bytes)
            except Exception:
                return None
    except Exception:
        return None


def _parse_docs_url_for_ids(url):
    """Extract project GUID and folder GUID from an Autodesk Docs URL if present.

    Returns (project_guid: Guid or None, folder_guid: Guid or None).
    """
    if not url:
        return None, None
    proj_guid = None
    folder_guid = None
    try:
        mproj = re.search(r"/projects/([0-9a-fA-F\-]{36})", url)
        if mproj:
            try:
                proj_guid = Guid(mproj.group(1))
            except Exception:
                proj_guid = None
        mfld = re.search(r"fs\.folder:co\.([A-Za-z0-9_\-]+)", url)
        if mfld:
            folder_guid = _decode_folder_token_to_guid(mfld.group(1))
    except Exception:
        pass
    return proj_guid, folder_guid


def _select_cloud_project(app, fallback_folder_guid_str=None, fallback_folder_url=None):
    """Return (project, folderGuid) tuple or (None, None) if cancelled.
    Tries Application.GetCloudModelProjects; if unavailable, prompt user for GUIDs.

    For manual mode, only Project GUID is required. Folder GUID is optional; if omitted,
    the save routine will attempt an overload that defaults to the root folder.
    """
    get_projects = getattr(app, 'GetCloudModelProjects', None)
    if not get_projects:
        # Manual fallback: derive from URL if provided; else ask user for IDs
        project_guid = None
        folder_guid = None
        if fallback_folder_url:
            p_from_url, f_from_url = _parse_docs_url_for_ids(fallback_folder_url)
            project_guid = p_from_url or None
            folder_guid = f_from_url or None

        if project_guid is None:
            proj_str = forms.ask_for_string(default='', prompt='Enter ACC/BIM 360 Project GUID', title='Cloud Project (Manual)')
            if not proj_str:
                return None, None
            try:
                project_guid = Guid(proj_str)
            except Exception:
                forms.alert('Invalid Project GUID format. Aborting.')
                return None, None
        # Prefer JSON-provided folder GUID when available
        # Only override if it parses; do NOT clobber a GUID decoded from URL on failure.
        if fallback_folder_guid_str:
            try:
                folder_guid = Guid(fallback_folder_guid_str)
            except Exception:
                pass
        if folder_guid is None:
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

    Handles differing API overloads across Revit versions by attempting:
      1) SaveAsCloudModel(projectGuid, folderGuid, modelName, options)
      2) SaveAsCloudModel(projectGuid, folderGuid, modelName)
      3) SaveAsCloudModel(projectGuid, modelName, options)
      4) SaveAsCloudModel(projectGuid, modelName)

    If required overload needs a folder GUID and none is available, this will raise.
    """
    try:
        method = getattr(doc, 'SaveAsCloudModel', None)
        if not method:
            raise NotImplementedError('SaveAsCloudModel API not found on this Revit version.')

        # Try to create CloudModelSaveOptions if available
        options = None
        try:
            from Autodesk.Revit.DB import CloudModelSaveOptions  # type: ignore
            try:
                options = CloudModelSaveOptions()
            except Exception:
                options = None
        except Exception:
            options = None

        # Attempt overloads in order
        # 1) project, folder, name, options
        if folder_guid is not None and options is not None:
            try:
                method(project.ProjectGuid, folder_guid, model_name, options)
                return True, None
            except TypeError:
                pass

        # 2) project, folder, name
        if folder_guid is not None:
            try:
                method(project.ProjectGuid, folder_guid, model_name)
                return True, None
            except TypeError as ex:
                # If API demands options (4 args), fall through to try with options
                if options is None:
                    # Can't satisfy this overload without options
                    last_type_err = ex
                else:
                    try:
                        method(project.ProjectGuid, folder_guid, model_name, options)
                        return True, None
                    except Exception as ex2:
                        last_type_err = ex2

        # 3) project, name, options
        if options is not None:
            try:
                method(project.ProjectGuid, model_name, options)
                return True, None
            except TypeError:
                pass

        # 4) project, name
        try:
            method(project.ProjectGuid, model_name)
            return True, None
        except Exception as ex:
            return False, ex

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
    # Optional folder GUID/URL from JSON (if file selected and key present)
    fallback_folder_guid_str = None
    fallback_folder_url = None
    def _get_ci(d, *keys):
        if not isinstance(d, dict):
            return None
        for k in keys:
            if k in d:
                return d.get(k)
        # case-insensitive search
        low = {str(k).lower(): v for k, v in d.items()}
        for k in keys:
            v = low.get(str(k).lower())
            if v is not None:
                return v
        return None

    try:
        if info:
            root = info.get('ProjectInfo') if isinstance(info, dict) else None
            if isinstance(root, dict):
                fallback_folder_guid_str = _get_ci(root, 'project_folder_GUID', 'project_folder_guid')
                fallback_folder_url = _get_ci(root, 'project_folder_url', 'project_folder_URL', 'project_folder_URI', 'project_folder_href')
            elif isinstance(info, dict):
                fallback_folder_guid_str = _get_ci(info, 'project_folder_GUID', 'project_folder_guid')
                fallback_folder_url = _get_ci(info, 'project_folder_url', 'project_folder_URL', 'project_folder_URI', 'project_folder_href')
    except Exception:
        fallback_folder_guid_str = None
        fallback_folder_url = None

    cloud_project, preselected_folder_guid = _select_cloud_project(app, fallback_folder_guid_str, fallback_folder_url)
    if not cloud_project:
        return

    # Attempt to resolve Architectural folder if none provided already
    folder_guid = preselected_folder_guid or _find_folder_guid_for_path(cloud_project, TARGET_CLOUD_FOLDER_PATH)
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

