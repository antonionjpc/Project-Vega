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
import clr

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

# ----------------------------------------------------------------------------------
# Minimal Progress UI (3 phases)
# ----------------------------------------------------------------------------------

def _load_progress_ui():
    """Load and show the simple 3-phase progress window if XAML exists."""
    try:
        xaml_path = os.path.join(os.path.dirname(__file__), 'progress.xaml')
        if os.path.exists(xaml_path):
            wnd = forms.WPFWindow(xaml_path)
            _progress_set(wnd, 1, 'pending', 'Create model from template', 'Waiting…')
            _progress_set(wnd, 2, 'pending', 'Initial cloud save', 'Waiting…')
            _progress_set(wnd, 3, 'pending', 'Apply project info and enable worksharing', 'Waiting…')
            try:
                wnd.Show()
            except Exception:
                pass
            return wnd
    except Exception:
        return None
    return None


def _progress_set(wnd, phase_idx, status, message=None, detail=None):
    """Update a phase tile: status in {'pending','active','done','fail'} using theme brushes.

    Prefers XAML resource brushes (AccentPending/Active/Done/Fail, TileBg*, Fg*) and
    falls back to hex colors via BrushConverter when resources are missing.
    """
    try:
        if wnd is None:
            return
        icon_name = 'Icon{0}'.format(phase_idx)
        text_name = 'Text{0}'.format(phase_idx)
        detail_name = 'Detail{0}'.format(phase_idx)
        accent_name = 'Accent{0}'.format(phase_idx)
        tile_name = 'Tile{0}'.format(phase_idx)
        icon = getattr(wnd, icon_name, None)
        text = getattr(wnd, text_name, None)
        detail_tb = getattr(wnd, detail_name, None)
        accent = getattr(wnd, accent_name, None)
        tile = getattr(wnd, tile_name, None)
        if text is not None and message:
            text.Text = message
        if detail_tb is not None and detail is not None:
            detail_tb.Text = detail

        # Helper to get brush from resources or hex string
        def _res_brush(key, hex_fallback):
            b = None
            try:
                b = wnd.TryFindResource(key)
            except Exception:
                b = None
            if b is None and hex_fallback:
                try:
                    from System.Windows.Media import BrushConverter  # type: ignore
                    conv = BrushConverter()
                    b = conv.ConvertFromString(hex_fallback)
                except Exception:
                    b = None
            return b

        # Map status to accent/tile brushes
        col_map = {
            'pending': ('AccentPending', '#FF9E9E9E', 'TileBg', '#FF151517'),
            'active':  ('AccentActive',  '#FF4FC3F7', 'TileBgActive', '#FF1E1E22'),
            'done':    ('AccentDone',    '#FF81C784', 'TileBgDone', '#FF162018'),
            'fail':    ('AccentFail',    '#FFE57373', 'TileBgFail', '#FF1F1616'),
        }
        a_key, a_hex, t_key, t_hex = col_map.get(status, col_map['pending'])
        accent_br = _res_brush(a_key, a_hex)
        tile_br = _res_brush(t_key, t_hex)
        fg_bright_br = _res_brush('FgBright', '#FFFFFFFF')
        fg_dim_br = _res_brush('FgDim', '#FFBFBFBF')

        # Icon glyph
        if status == 'active':
            glyph = u"\uE895"  # Sync
        elif status == 'done':
            glyph = u"\uE73E"  # CheckMark
        elif status == 'fail':
            glyph = u"\uEA39"  # StatusErrorFull
        else:
            glyph = u"\uE9F5"  # Clock

        if icon is not None:
            try:
                icon.Text = glyph
                if accent_br is not None:
                    icon.Foreground = accent_br
            except Exception:
                icon.Text = glyph
        if text is not None and fg_bright_br is not None:
            try:
                text.Foreground = fg_bright_br
            except Exception:
                pass
        if detail_tb is not None:
            try:
                if status == 'pending':
                    if fg_dim_br is not None:
                        detail_tb.Foreground = fg_dim_br
                else:
                    if accent_br is not None:
                        detail_tb.Foreground = accent_br
            except Exception:
                pass
        if accent is not None and accent_br is not None:
            try:
                accent.Background = accent_br
            except Exception:
                pass
        if tile is not None and tile_br is not None:
            try:
                tile.Background = tile_br
            except Exception:
                pass
    except Exception:
        pass


def _wire_proceed(progress_wnd, action):
    """Bind the Proceed button to invoke 'action' and then close the progress window."""
    if progress_wnd is None:
        return
    try:
        btn = getattr(progress_wnd, 'ProceedButton', None)
        if btn is None:
            return
        def _on_click(sender, args):
            try:
                if callable(action):
                    action()
            except Exception:
                pass
            try:
                progress_wnd.Close()
            except Exception:
                pass
        btn.Click += _on_click
    except Exception:
        pass


def _launch_param_confirm(doc, info):
    """Open confirmation window for project parameters and apply on user action."""
    try:
        xaml_path = os.path.join(os.path.dirname(__file__), 'confirm_params.xaml')
        if not os.path.exists(xaml_path):
            forms.alert('Missing confirm_params.xaml')
            return
        wnd = forms.WPFWindow(xaml_path)

        # Prefer inner ProjectInfo if present
        data = info.get('ProjectInfo') if isinstance(info, dict) and isinstance(info.get('ProjectInfo'), dict) else info
        data = data if isinstance(data, dict) else {}
        low = {str(k).lower(): v for k, v in data.items()} if data else {}

        # Determine which fields to show based on ParamMapping.json if present
        allowed_keys = _load_param_mapping_keys()

        # Prefill
        def _set(name, key):
            try:
                tb = getattr(wnd, name, None)
                if tb is not None:
                    val = low.get(key)
                    tb.Text = '' if val is None else str(val)
            except Exception:
                pass
        _set('TB_project_name', 'project_name')
        _set('TB_project_number', 'project_number')
        _set('TB_client_name', 'client_name')
        _set('TB_address', 'address')
        _set('TB_status', 'status')
        _set('TB_issue_date', 'issue_date')
        _set('TB_organization_name', 'organization_name')
        _set('TB_organization_desc', 'organization_desc')

        # Hide rows not present in mapping (if mapping provided)
        try:
            from System.Windows import Visibility  # type: ignore
            COLLAPSED = Visibility.Collapsed
        except Exception:
            COLLAPSED = 2
        def _maybe_hide(row_name, key):
            try:
                panel = getattr(wnd, row_name, None)
                if panel is not None and allowed_keys is not None and key not in allowed_keys and str(key).lower() not in [k.lower() for k in allowed_keys]:
                    panel.Visibility = COLLAPSED
            except Exception:
                pass
        _maybe_hide('Row_project_name', 'project_name')
        _maybe_hide('Row_project_number', 'project_number')
        _maybe_hide('Row_client_name', 'client_name')
        _maybe_hide('Row_address', 'address')
        _maybe_hide('Row_status', 'status')
        _maybe_hide('Row_issue_date', 'issue_date')
        _maybe_hide('Row_organization_name', 'organization_name')
        _maybe_hide('Row_organization_desc', 'organization_desc')

        # Button handlers
        def _cancel(sender, args):
            try:
                wnd.Close()
            except Exception:
                pass

        def _apply(sender, args):
            try:
                payload = {
                    'project_name': getattr(wnd, 'TB_project_name').Text if getattr(wnd, 'TB_project_name', None) else None,
                    'project_number': getattr(wnd, 'TB_project_number').Text if getattr(wnd, 'TB_project_number', None) else None,
                    'client_name': getattr(wnd, 'TB_client_name').Text if getattr(wnd, 'TB_client_name', None) else None,
                    'address': getattr(wnd, 'TB_address').Text if getattr(wnd, 'TB_address', None) else None,
                    'status': getattr(wnd, 'TB_status').Text if getattr(wnd, 'TB_status', None) else None,
                    'issue_date': getattr(wnd, 'TB_issue_date').Text if getattr(wnd, 'TB_issue_date', None) else None,
                    'organization_name': getattr(wnd, 'TB_organization_name').Text if getattr(wnd, 'TB_organization_name', None) else None,
                    'organization_desc': getattr(wnd, 'TB_organization_desc').Text if getattr(wnd, 'TB_organization_desc', None) else None,
                }
                # Filter to known PI fields and intersect with external mapping keys
                payload = _filter_project_info_fields(payload, allowed_keys)
                applied, failed = [], []
                with revit.Transaction('Apply Project Information (Confirm)'):
                    applied, failed = _set_project_info(doc, payload)
                if applied:
                    output.print_md('*Applied project info fields (confirm):* {}'.format(', '.join(applied)))
                if failed:
                    output.print_md('*Skipped/unmapped fields (confirm):* {}'.format(', '.join(failed)))
            except Exception as ex:
                forms.alert('Failed to apply parameters: {}'.format(ex), exitscript=False)
            finally:
                try:
                    wnd.Close()
                except Exception:
                    pass

        try:
            btn_a = getattr(wnd, 'BtnApply', None)
            if btn_a is not None:
                btn_a.Click += _apply
            btn_c = getattr(wnd, 'BtnCancel', None)
            if btn_c is not None:
                btn_c.Click += _cancel
        except Exception:
            pass

        try:
            wnd.ShowDialog()
        except Exception:
            try:
                wnd.Show()
            except Exception:
                pass
    except Exception:
        pass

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


def _first_non_null_guid(*candidates):
    """Return the first candidate that can be coerced into System.Guid, else None."""
    for c in candidates:
        if c is None:
            continue
        try:
            # Most SDK Id types stringify to the GUID format; this covers Guid passthrough and strings
            return Guid(str(c))
        except Exception:
            continue
    return None


def _filter_project_info_fields(info_dict, allowed_keys=None):
    """Return only keys that map to known Project Information parameters.

    Filters out metadata like account_id, folder tokens/URLs, etc.
    """
    if not isinstance(info_dict, dict):
        return {}
    allowed_parammap = set([k.lower() for k in ParamMapping.keys() if k])
    if allowed_keys:
        try:
            allowed_ext = set([str(k).lower() for k in allowed_keys])
            allowed = allowed_parammap.intersection(allowed_ext)
        except Exception:
            allowed = allowed_parammap
    else:
        allowed = allowed_parammap
    filtered = {}
    for k, v in info_dict.items():
        try:
            if str(k).lower() in allowed and v is not None:
                filtered[k] = v
        except Exception:
            continue
    return filtered


def _load_param_mapping_keys():
    """Load field keys from ParamMapping.json if present.

    Accepts both valid JSON (dict with ParamMapping) and pseudo-JSON where RHS
    are tokens like BuiltInParameter.PROJECT_NAME. Returns a set of keys.
    """
    try:
        pm_path = os.path.join(os.path.dirname(__file__), 'ParamMapping.json')
        if not os.path.exists(pm_path):
            return None
        text = ''
        with io.open(pm_path, 'r', encoding='utf-8') as fp:
            text = fp.read()
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                pm = data.get('ParamMapping') if isinstance(data.get('ParamMapping'), dict) else data
                if isinstance(pm, dict):
                    return set([str(k) for k in pm.keys()])
        except Exception:
            pass
        # Fallback: extract keys via regex on left-hand sides of key:value pairs inside ParamMapping block
        keys = set()
        m = re.search(r'"?ParamMapping"?\s*:\s*\{([\s\S]*?)\}', text)
        block = m.group(1) if m else text
        for km in re.finditer(r'"([A-Za-z0-9_]+)"\s*:', block):
            keys.add(km.group(1))
        return keys if keys else None
    except Exception:
        return None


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
    folder_urn = None
    try:
        mproj = re.search(r"/projects/([0-9a-fA-F\-]{36})", url)
        if mproj:
            try:
                proj_guid = Guid(mproj.group(1))
            except Exception:
                proj_guid = None
        mfld = re.search(r"(urn:adsk\.wipprod:fs\.folder:co\.[A-Za-z0-9_\-]+)", url)
        if mfld:
            folder_urn = mfld.group(1)
            # Also try decoding token to a Guid for older APIs
            token_match = re.search(r"fs\.folder:co\.([A-Za-z0-9_\-]+)", folder_urn)
            if token_match:
                folder_guid = _decode_folder_token_to_guid(token_match.group(1))
    except Exception:
        pass
    return proj_guid, folder_guid, folder_urn


def _extract_folder_urn(url_or_text):
    if not url_or_text:
        return None
    try:
        m = re.search(r"(urn:adsk\.wipprod:fs\.folder:co\.[A-Za-z0-9_\-]+)", url_or_text)
        return m.group(1) if m else None
    except Exception:
        return None


def _folder_id_variants_from_urn(folder_urn):
    """Return a list of plausible folderId strings for the 2025 API from a folder URN.

    Examples from 'urn:adsk.wipprod:fs.folder:co.xZ-cVwPJS86SJ4E7GGzvEg':
      - 'urn:adsk.wipprod:fs.folder:co.xZ-cVwPJS86SJ4E7GGzvEg' (full URN)
      - 'co.xZ-cVwPJS86SJ4E7GGzvEg' (co-prefixed id)
      - 'fs.folder:co.xZ-cVwPJS86SJ4E7GGzvEg' (without urn prefix)
    """
    variants = []
    if not folder_urn:
        return variants
    variants.append(folder_urn)
    try:
        m = re.search(r"fs\.folder:co\.([A-Za-z0-9_\-]+)", folder_urn)
        if m:
            token = m.group(1)
            variants.append('co.' + token)
            variants.append('fs.folder:co.' + token)
    except Exception:
        pass
    # Deduplicate preserving order
    seen = set()
    uniq = []
    for v in variants:
        if v not in seen:
            seen.add(v)
            uniq.append(v)
    return uniq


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
            try:
                p_from_url, f_from_url, _folder_urn = _parse_docs_url_for_ids(fallback_folder_url)
            except Exception:
                # Backward compatibility if function returns only two values
                parsed = _parse_docs_url_for_ids(fallback_folder_url)
                try:
                    p_from_url, f_from_url = parsed
                except Exception:
                    p_from_url, f_from_url = None, None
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
    # Folder selection simplified - try root (support various property names)
    folder_guid = _first_non_null_guid(
        getattr(project, 'RootFolderGuid', None),
        getattr(project, 'RootFolderId', None),
        getattr(project, 'DefaultFolderId', None),
        getattr(project, 'RootFolderGUID', None)
    ) or getattr(project, 'ProjectGuid', None)
    return project, folder_guid


def _save_as_cloud(doc, project, folder_guid, model_name, folder_url=None, account_guid_str=None):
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

        # Introspect available overloads and print their parameter types (aids 2025 binding issues)
        try:
            tdoc = doc.GetType()
            sigs = []
            four_arg_string_tail = False
            for m in tdoc.GetMethods():
                if m.Name == 'SaveAsCloudModel':
                    try:
                        pars = list(m.GetParameters())
                        ptypes = [p.ParameterType.FullName for p in pars]
                        pnames = [p.Name for p in pars]
                        sigs.append('({}) names=({})'.format(', '.join(ptypes), ', '.join(pnames)))
                        if len(pars) == 4 and ptypes == ['System.Guid', 'System.Guid', 'System.String', 'System.String']:
                            four_arg_string_tail = True
                    except Exception:
                        continue
            if sigs:
                output.print_md('*SaveAsCloudModel overloads on this build:*\n- ' + '\n- '.join(sigs))
        except Exception:
            pass

        # Try to create CloudModelSaveOptions if available and hydrate with a name
        options = None
        typed_null_options = None
        try:
            from Autodesk.Revit.DB import CloudModelSaveOptions  # type: ignore
            try:
                options = CloudModelSaveOptions()
                # Some builds honor ModelName on options; set if property exists
                try:
                    if hasattr(options, 'ModelName'):
                        setattr(options, 'ModelName', model_name)
                except Exception:
                    pass
                # OverwriteExisting can help if a conflicting placeholder exists
                try:
                    if hasattr(options, 'OverwriteExisting'):
                        setattr(options, 'OverwriteExisting', True)
                except Exception:
                    pass
                # Build a typed null for overload resolution if needed
                try:
                    typed_null_options = clr.Convert(None, CloudModelSaveOptions)
                except Exception:
                    typed_null_options = None
            except Exception:
                options = None
        except Exception:
            # Reflection fallback to locate the type and create instance / typed null
            try:
                from System import Type, Activator
                t = Type.GetType('Autodesk.Revit.DB.CloudModelSaveOptions, RevitAPI')
                if t is not None:
                    try:
                        options = Activator.CreateInstance(t)
                        # Try set properties by reflection
                        try:
                            prop = t.GetProperty('ModelName')
                            if prop is not None:
                                prop.SetValue(options, model_name, None)
                        except Exception:
                            pass
                        try:
                            prop2 = t.GetProperty('OverwriteExisting')
                            if prop2 is not None:
                                prop2.SetValue(options, True, None)
                        except Exception:
                            pass
                    except Exception:
                        options = None
                    try:
                        typed_null_options = clr.Convert(None, t)
                    except Exception:
                        typed_null_options = None
            except Exception:
                options = None

        attempts = []
        # If build exposes (Guid, Guid, String, String), prepare inputs: accountId, projectId, folderId(string), modelName
        if 'four_arg_string_tail' in locals() and four_arg_string_tail:
            # Prefer explicit account id from JSON if provided
            account_guid = None
            if account_guid_str:
                try:
                    acc_clean = str(account_guid_str).strip()
                    if acc_clean.lower().startswith('b.'):
                        acc_clean = acc_clean[2:]
                    account_guid = Guid(acc_clean)
                except Exception:
                    account_guid = None
            # Else try reading from project object
            if account_guid is None:
                account_guid = _first_non_null_guid(
                    getattr(project, 'AccountGuid', None),
                    getattr(project, 'AccountId', None),
                    getattr(project, 'HubGuid', None),
                    getattr(project, 'HubId', None)
                )
            if account_guid is None:
                # Prompt user for Account/Hub GUID (accept b.<guid> too)
                acc_str = forms.ask_for_string(default='', prompt='Enter ACC Account (Hub) Id GUID (accepts b.<guid>)', title='Cloud Account Id')
                if not acc_str:
                    return False, Exception('Missing Account Id')
                acc_clean = acc_str.strip()
                if acc_clean.lower().startswith('b.'):
                    acc_clean = acc_clean[2:]
                try:
                    account_guid = Guid(acc_clean)
                except Exception as ex:
                    return False, ex

            project_guid = getattr(project, 'ProjectGuid', None)
            if not project_guid:
                return False, Exception('Missing Project Guid on project object')

            folder_id_str = None
            if folder_url:
                folder_id_str = _extract_folder_urn(folder_url)
            if not folder_id_str:
                # last-chance prompt
                pasted = forms.ask_for_string(default='', prompt='Paste ACC folder URL or URN (urn:adsk.wipprod:fs.folder:co.XXXX)', title='Cloud Folder Id')
                folder_id_str = _extract_folder_urn(pasted)
            if not folder_id_str:
                return False, Exception('Missing Folder Id (URN)')

            # Generate folderId variants
            folder_variants = _folder_id_variants_from_urn(folder_id_str)

            # Prefer exact signature first, with retry on account id mismatch, and try folder variants and swapped arg order
            def _account_project_folder_model_with_retry():
                acct = account_guid
                last_ex = None
                for _i in range(3):
                    for fid in folder_variants:
                        try:
                            return method(acct, project_guid, fid, model_name)
                        except Exception as ex:
                            last_ex = ex
                            msg = str(ex)
                            if ('unauthorized' in msg.lower()) or ('invalid for the given account' in msg.lower()):
                                break  # break folder loop to retry account id
                            # try swapped account/project just in case
                            try:
                                return method(project_guid, acct, fid, model_name)
                            except Exception:
                                pass
                            continue
                    # account retry prompt
                    acc_str = forms.ask_for_string(default='', prompt='Account/Hub Id does not match project. Enter another Account (Hub) Id GUID (accepts b.<guid>)', title='Cloud Account Id Retry')
                    if not acc_str:
                        break
                    acc_clean = acc_str.strip()
                    if acc_clean.lower().startswith('b.'):
                        acc_clean = acc_clean[2:]
                    try:
                        acct = Guid(acc_clean)
                    except Exception as ex2:
                        last_ex = ex2
                        break
                if last_ex:
                    raise last_ex
            attempts.append(('account, project, folderId(string), modelName', _account_project_folder_model_with_retry))
        # Build a list of callable attempts; do not bail after the first runtime exception
        # Special-case: if Revit exposes (Guid, Guid, String, String), prefer passing a non-empty description/comment first
        try:
            if 'four_arg_string_tail' in locals() and four_arg_string_tail and folder_guid is not None:
                attempts.append(('project, folder, name, comment',
                                 lambda: method(project.ProjectGuid, folder_guid, model_name, "Initial upload")))
                attempts.append(('project, folder, name, empty-string',
                                 lambda: method(project.ProjectGuid, folder_guid, model_name, "")))
        except Exception:
            pass
        if folder_guid is not None and options is not None:
            attempts.append(('project, folder, name, options',
                             lambda: method(project.ProjectGuid, folder_guid, model_name, options)))
        if folder_guid is not None and typed_null_options is not None:
            # Force selection of the 4-arg overload by passing a typed null
            attempts.append(('project, folder, name, typed-null-options',
                             lambda: method(project.ProjectGuid, folder_guid, model_name, typed_null_options)))
        if folder_guid is not None:
            # Some builds require 4 args but accept null options
            attempts.append(('project, folder, name, None',
                             lambda: method(project.ProjectGuid, folder_guid, model_name, None)))
            attempts.append(('project, folder, name',
                             lambda: method(project.ProjectGuid, folder_guid, model_name)))
        if options is not None:
            attempts.append(('project, name, options',
                             lambda: method(project.ProjectGuid, model_name, options)))
        if typed_null_options is not None:
            attempts.append(('project, name, typed-null-options',
                             lambda: method(project.ProjectGuid, model_name, typed_null_options)))
        attempts.append(('project, name',
                         lambda: method(project.ProjectGuid, model_name)))

        # Reflection-based attempts to directly invoke exact arities (helps when binder insists on 4 args)
        def _invoke_reflect(arg_count):
            tdoc = doc.GetType()
            methods = [m for m in tdoc.GetMethods() if m.Name == 'SaveAsCloudModel' and len(m.GetParameters()) == arg_count]
            last_ex = None
            for mi in methods:
                try:
                    if arg_count == 4 and folder_guid is not None:
                        pars = list(mi.GetParameters())
                        # Build a typed object array for Invoke
                        from System import Array as NetArray
                        from System import Object as NetObject
                        if pars[3].ParameterType.FullName == 'System.String':
                            args = NetArray[NetObject]([project.ProjectGuid, folder_guid, model_name, "Initial upload"])  # version/comment string
                            mi.Invoke(doc, args)
                        else:
                            args = NetArray[NetObject]([project.ProjectGuid, folder_guid, model_name, None])
                            mi.Invoke(doc, args)
                        return True, None
                    if arg_count == 3 and folder_guid is not None:
                        from System import Array as NetArray
                        from System import Object as NetObject
                        args = NetArray[NetObject]([project.ProjectGuid, folder_guid, model_name])
                        mi.Invoke(doc, args)
                        return True, None
                    if arg_count == 2:
                        from System import Array as NetArray
                        from System import Object as NetObject
                        args = NetArray[NetObject]([project.ProjectGuid, model_name])
                        mi.Invoke(doc, args)
                        return True, None
                except Exception as ex:
                    last_ex = ex
                    continue
            return False, last_ex

        def _make_reflect_thunk(arg_count):
            def _t():
                ok, err = _invoke_reflect(arg_count)
                if not ok:
                    if err:
                        raise err
                    raise Exception('reflect {}-arg failed'.format(arg_count))
            return _t

        # Place reflection attempts early for 4-arg (string tail will pass empty string)
        attempts.insert(0, ('reflect: 4-arg (project, folder, name, null|"")', _make_reflect_thunk(4)))

        last_err = None
        for desc, thunk in attempts:
            try:
                try:
                    output.print_md('*Trying SaveAsCloudModel overload:* {}'.format(desc))
                except Exception:
                    pass
                thunk()
                try:
                    output.print_md('**SaveAsCloudModel succeeded using:** {}'.format(desc))
                except Exception:
                    pass
                return True, None
            except TypeError as te:
                # Overload mismatch; continue trying others
                last_err = te
                try:
                    output.print_md('  - attempt failed (TypeError): {} -> {}'.format(desc, te))
                except Exception:
                    pass
                continue
            except Exception as ex:
                # If the modelName complaint arises, still try other overloads
                last_err = ex
                try:
                    output.print_md('  - attempt failed (Exception): {} -> {}'.format(desc, ex))
                except Exception:
                    pass
                continue
        return False, last_err

    except Exception as ex:  # noqa: BLE001
        return False, ex

def _resave_cloud_as_workshared(doc):
    """Enable worksharing AFTER initial cloud save, then resave.

    For non-workshared cloud models saved via 2025 API, use EnableCloudWorksharing().
    Fallback to EnableWorksharing for local or older APIs.
    """
    # If already workshared, just save
    try:
        if getattr(doc, 'IsWorkshared', False):
            try:
                doc.Save()
                return True, None
            except Exception as ex:
                return False, ex
    except Exception:
        pass

    # Prefer cloud-specific API when present
    try:
        enable_cloud = getattr(doc, 'EnableCloudWorksharing', None)
        if callable(enable_cloud):
            enable_cloud()
        else:
            ok, err = _enable_worksharing(doc)
            if not ok:
                return False, err
    except Exception as ex:
        return False, ex

    # Save back to persist worksharing state
    try:
        try:
            fh = doc.GetFailureHandlingOptions()
            fh.SetFailuresPreprocessor(SilentFailureProcessor())
            doc.SetFailureHandlingOptions(fh)
        except Exception:  # noqa: BLE001
            pass
        doc.Save()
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
        found_guid = (
            getattr(next_obj, 'FolderGuid', None) or
            getattr(next_obj, 'FolderId', None) or
            getattr(next_obj, 'Guid', None)
        )
        # Descend if children are available
        children = getattr(next_obj, 'Children', None) or getattr(next_obj, 'SubFolders', None)
        if children:
            try:
                current_level = list(children)
            except Exception:  # noqa: BLE001
                break
        else:
            current_level = []
    # Coerce to Guid and provide robust fallbacks
    return _first_non_null_guid(
        found_guid,
        getattr(project, 'RootFolderGuid', None),
        getattr(project, 'RootFolderId', None),
        getattr(project, 'DefaultFolderId', None),
        getattr(project, 'RootFolderGUID', None),
        getattr(project, 'ProjectGuid', None)
    )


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


def _clean_model_name(raw):
    """Sanitize a cloud model name to safe characters and ensure non-empty.

    Allowed: letters, digits, space, _ - . ( ) +
    Others are replaced with underscore, sequences collapsed, trimmed.
    """
    if not raw:
        return ''
    # Replace disallowed chars
    cleaned = []
    prev_us = False
    allowed = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _-.()+')
    for ch in raw:
        if ch in allowed:
            cleaned.append(ch)
            prev_us = False
        else:
            if not prev_us:
                cleaned.append('_')
                prev_us = True
    name = ''.join(cleaned).strip(' _.-')
    # Avoid empty
    return name


def _build_model_name(info_dict):
    """Build a default model name using client and project/building from JSON.

    Accepts either the root JSON or the inner ProjectInfo. Key lookup is case-insensitive.
    """
    if not isinstance(info_dict, dict):
        info_dict = {}
    # Case-insensitive view
    low = {}
    try:
        low = {str(k).lower(): v for k, v in info_dict.items()}
    except Exception:
        pass

    client = low.get('client_name') or low.get('client') or 'Client'
    project_or_building_options = []
    if low.get('project_name'):
        project_or_building_options.append(('Project Name', low.get('project_name')))
    if low.get('building_name'):
        project_or_building_options.append(('Building Name', low.get('building_name')))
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
    # Load external ParamMapping keys if provided to constrain fields
    allowed_keys = _load_param_mapping_keys()

    # Launch progress UI (non-blocking)
    _progress = _load_progress_ui()
    if _progress:
        _progress_set(_progress, 1, 'active', 'Create model from template', 'Loading template…')

    # Always Cloud per revised requirement
    # Optional folder GUID/URL from JSON (if file selected and key present)
    fallback_folder_guid_str = None
    fallback_folder_url = None
    fallback_account_guid_str = None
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
                fallback_account_guid_str = _get_ci(root, 'account_id', 'account_GUID', 'account_guid', 'hub_id', 'hub_guid')
            elif isinstance(info, dict):
                fallback_folder_guid_str = _get_ci(info, 'project_folder_GUID', 'project_folder_guid')
                fallback_folder_url = _get_ci(info, 'project_folder_url', 'project_folder_URL', 'project_folder_URI', 'project_folder_href')
                fallback_account_guid_str = _get_ci(info, 'account_id', 'account_GUID', 'account_guid', 'hub_id', 'hub_guid')
    except Exception:
        fallback_folder_guid_str = None
        fallback_folder_url = None

    cloud_project, preselected_folder_guid = _select_cloud_project(app, fallback_folder_guid_str, fallback_folder_url)
    if not cloud_project:
        return

    # Attempt to resolve Architectural folder if none provided already
    # Ensure we pick a valid root folder Guid across API variants
    if preselected_folder_guid is None:
        preselected_folder_guid = _first_non_null_guid(
            getattr(cloud_project, 'RootFolderGuid', None),
            getattr(cloud_project, 'RootFolderId', None),
            getattr(cloud_project, 'DefaultFolderId', None),
            getattr(cloud_project, 'RootFolderGUID', None)
        )

    folder_guid = preselected_folder_guid or _find_folder_guid_for_path(cloud_project, TARGET_CLOUD_FOLDER_PATH)
    if folder_guid == getattr(cloud_project, 'ProjectGuid', None):
        output.print_md('*Could not locate Architectural folder; using project root.*')
    try:
        output.print_md('*Cloud Project:* {} ({})'.format(getattr(cloud_project, 'ProjectName', 'Unknown'), getattr(cloud_project, 'ProjectGuid', ''))) 
        output.print_md('*Target Folder Guid:* {}'.format(str(folder_guid)))
    except Exception:
        pass

    # Create the project document
    output.print_md('### Creating model from template')
    try:
        new_doc = app.NewProjectDocument(template_path)
    except Exception as ex:  # noqa: BLE001
        forms.alert('Failed to create document from template: {}'.format(ex))
        if _progress:
            _progress_set(_progress, 1, 'fail', 'Failed to create model from template', 'Check template path and access permissions')
        return
    if _progress:
        try:
            tpl_name = os.path.basename(template_path)
        except Exception:
            tpl_name = 'Template'
        _progress_set(_progress, 1, 'done', 'Created model from template', tpl_name)
        proj_name = getattr(cloud_project, 'ProjectName', 'Project')
        _progress_set(_progress, 2, 'active', 'Initial cloud save', 'Project: {0}'.format(proj_name))

    # Build and confirm model name
    # Use inner ProjectInfo when present so default name picks up client/project from JSON
    info_for_name = info
    if isinstance(info, dict) and isinstance(info.get('ProjectInfo'), dict):
        info_for_name = info.get('ProjectInfo')
    suggested = _build_model_name(info_for_name)
    user_name = forms.ask_for_string(default=suggested, prompt='Confirm Cloud Model Name', title='Cloud Model Name')
    if not user_name or not user_name.strip():
        forms.alert('Model name is required. Aborting.')
        return
    model_name = _clean_model_name(user_name.strip())
    if not model_name:
        forms.alert('Model name is empty after sanitizing invalid characters. Please try a simpler name.')
        return
    # Truncate overly long names proactively (defensive)
    if len(model_name) > 120:
        model_name = model_name[:120].rstrip(' _.-')
    try:
        output.print_md('*Using cloud model name:* "{}" ({} chars)'.format(model_name, len(model_name)))
    except Exception:
        pass

    # Initial cloud save (non-workshared yet)
    output.print_md('### Initial Cloud Save (pre-worksharing)')
    success, err = _save_as_cloud(new_doc, cloud_project, folder_guid, model_name, fallback_folder_url, fallback_account_guid_str)
    if not success:
        forms.alert('Initial cloud save failed: {}\nAborting.'.format(err))
        if _progress:
            _progress_set(_progress, 2, 'fail', 'Initial cloud save failed', 'See output for details')
        return
    output.print_md('**Cloud model created (initial):** {} ({})'.format(model_name, cloud_project.ProjectName))
    if _progress:
        _progress_set(_progress, 2, 'done', 'Initial cloud save complete', 'Model: {0}'.format(model_name))
        _progress_set(_progress, 3, 'active', 'Apply project info and enable worksharing', 'Applying project info, then enabling worksharing…')

    # Apply project info AFTER initial save (still valid) then enable worksharing and re-save
    applied = []
    failed = []
    # Apply only the inner ProjectInfo dict when present
    with revit.Transaction('Apply Project Information (Post-Initial Save)'):
        if info:
            inner = info.get('ProjectInfo') if isinstance(info, dict) else None
            payload = inner if isinstance(inner, dict) else info
            payload = _filter_project_info_fields(payload, allowed_keys)
            applied, failed = _set_project_info(new_doc, payload)
    if applied:
        output.print_md('*Applied project info fields:* {}'.format(', '.join(applied)))
    if failed:
        output.print_md('*Skipped/unmapped fields:* {}'.format(', '.join(failed)))

    output.print_md('### Enabling Worksharing & Resaving')
    ws_ok, ws_err = _resave_cloud_as_workshared(new_doc)
    if not ws_ok:
        forms.alert('Failed to enable worksharing after initial save: {}'.format(ws_err))
        output.print_md('**Model remains non-workshared.**')
        if _progress:
            _progress_set(_progress, 3, 'fail', 'Failed to enable worksharing', 'See output for details')
    else:
        output.print_md('**Worksharing enabled and saved back to cloud.**')
        if _progress:
            _progress_set(_progress, 3, 'done', 'Worksharing enabled and saved', 'Saved back to cloud')
            # Reveal the success panel and set focus to the proceed button
            try:
                panel = getattr(_progress, 'SuccessPanel', None)
                if panel is not None:
                    # Visibility.Visible == 0 in WPF
                    try:
                        from System.Windows import Visibility  # type: ignore
                        panel.Visibility = Visibility.Visible
                    except Exception:
                        panel.Visibility = 0
                text = getattr(_progress, 'SuccessText', None)
                if text is not None:
                    text.Text = 'New Cloud Model Created and Worksharing Enabled Successfully'
                btn = getattr(_progress, 'ProceedButton', None)
                if btn is not None:
                    try:
                        btn.Focus()
                    except Exception:
                        pass
            except Exception:
                pass
            # Wire proceed to open parameter confirmation
            try:
                _wire_proceed(_progress, lambda: _launch_param_confirm(new_doc, info))
            except Exception:
                pass
        # In some environments, PI may be writable only after enabling worksharing; retry if none applied
        if info and not applied:
            inner = info.get('ProjectInfo') if isinstance(info, dict) else None
            payload = inner if isinstance(inner, dict) else info
            payload = _filter_project_info_fields(payload, allowed_keys)
            if payload:
                with revit.Transaction('Apply Project Information (Post-Worksharing)'):
                    applied2, failed2 = _set_project_info(new_doc, payload)
                if applied2:
                    output.print_md('*Applied project info fields (post-worksharing):* {}'.format(', '.join(applied2)))
                if failed2:
                    output.print_md('*Skipped/unmapped fields (post-worksharing):* {}'.format(', '.join(failed2)))

    output.print_md('---')
    output.print_md('Process complete.')
    # Leave the progress window open on success so user can click "Proceed with Project Setup".
    # On failure paths above, we returned early.


if __name__ == '__main__':
    try:
        main()
    except Exception:  # noqa: BLE001
        output.print_md('### Unhandled Error')
        output.print_code(traceback.format_exc())
        forms.alert('An unexpected error occurred. See output panel for traceback.', exitscript=False)

