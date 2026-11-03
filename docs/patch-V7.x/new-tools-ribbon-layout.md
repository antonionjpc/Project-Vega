# Vega 2.0 ribbon layout

This page records the integrated ribbon inventory for Vega 2.0.0. The release
uses the pinned pyRevit `v7.0.0.26278+2233` source at
`ccc49398b26fece01eb16ac3c773070c86d9becc`; Vega-specific additions and
adaptations remain subject to the repository's applicable licenses.

## Integrated tools

| Ribbon tab / panel | Buttons |
|---|---|
| Vega / Drawing Set | **New:** Automatic Dimensions, 3D Measure; existing: Print Sheets, Viewport Lineweight, and drawing-set commands |
| Vega / Families | Cycle Types, Load More Types, Load Families, Save Families, Easy Swap, InPlace to Loadable |
| Vega / UI | **New:** Section Box Navigator, Diagnose Invisibility; and existing UI commands |
| Vega Admin / Admin | **New:** Relink Textures, Wipe AVF, Wipe External Services; and existing admin/diagnostic commands |
| Vega Admin / Family Fixes | **New:** Family Test; and existing family-fix commands |
| Vega / Config | HelpDocs, AutodeskTroubleshooting, About, Feedback, Reload, Search, Settings, and other existing configuration commands |

The six Families commands are individual buttons directly in the Families
panel, not inside a dropdown. Viewport Lineweight is also a direct button in
Drawing Set. Revit may collapse panels when ribbon space is
limited. Because moving the Families commands changes their hierarchy-derived
control identifiers, existing keyboard shortcuts or Quick Access Toolbar
entries may need rebinding. Restart Revit after deployment.

HelpDocs opens the generated tools documentation. AutodeskTroubleshooting
opens Autodesk's troubleshooting article index; its existing internal bundle
identity may still be Help Index.

## Deferred and future review

Issue Set Check is deferred. Its required sheet-number, titleblock-field,
revision, and export rules have not been defined, so no checks or interface
were invented. The Parameter Value picker, Parameters-to-Parameter, and Filter
Legend are excluded from this release.

Optional upstream candidates for a separately approved follow-up are **List
TitleBlocks on Sheets** and **Find Used View Templates Filters**. Query View
Sheet Placement may inform the existing Preflight report rather than become a
duplicate button. These are review candidates, not commitments; source presence
does not establish compatibility, value, or user requirements. Verify behavior,
dependencies, supported Revit versions, licenses, and host-test needs before
adopting or redistributing any upstream-derived code.

## Validation boundary

The eight additions are included in the release inventory. Live use in Revit
2025.5 verified startup, ribbon visibility, and basic use; this is not
exhaustive command acceptance or multi-version validation. See the
[release notes](vega-2.0-release.md) for further test limits, package
instructions, and rollback guidance.
