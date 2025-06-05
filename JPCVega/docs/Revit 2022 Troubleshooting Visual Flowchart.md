# Revit 2022 Troubleshooting Visual Flowchart

Below is a flowchart for new users to follow when troubleshooting common issues in Revit 2022, covering graphics, backgrounds, templates, space planning, and visualization.

---

```mermaid
flowchart TD
    Start([Start])
    GFXQ{Display / Graphics\nIssue?}
    GFX1[Check View Template\n- Correct template applied?\n- Element/category overrides?]
    GFX2{Resolved?}
    GFX3[Check Visibility/Graphics VG\n- Worksets links CAD backgrounds visible?\n- Annotation categories visible?]
    GFX4{Resolved?}
    GFX5[Check Phase & Discipline settings\n- Correct phase?\n- View set to correct discipline?]
    GFX6{Resolved?}
    GFX7[Contact BIM Manager]
    PERFQ{Model Performance\nIssue (Slow Lag Crash)?}
    PERF1[Audit & Purge Model\n- Remove unused families\n- Compact file]
    PERF2[Check for linked DWG/SKP files\n- Remove/unload unnecessary links]
    PERF3[Check hardware resources]
    PERF4{Resolved?}
    PERF5[Contact IT or escalate]
    LINKQ{Linked Models or Backgrounds Problem?}
    LINK1[Check Link Status & Paths\n- Links loaded and correct paths?]
    LINK2[Check Workset & VG settings\n- Links/backgrounds on visible worksets?]
    LINK3{Resolved?}
    LINK4[Reload or re-path backgrounds]
    LINK5[Consult template standards]
    SPQ{Using Space Planning or Light Template?}
    SP1[Correct light template used?\n- Missing content/schedules?]
    SP2{Resolved?}
    SP3[Reload template/families\n- Check placeholder content]
    SP4[Consult template documentation]
    VISQ{Visualization/Rendering (Enscape/SketchUp) Issues?}
    VIS1[Check plugin installation/updates\n- Up-to-date?]
    VIS2[Check GPU drivers\n- Review materials/settings]
    VIS3{Resolved?}
    VIS4[Reduce model complexity,\nuse proxies, restart software]
    VIS5[Consult Enscape/SketchUp support]
    FAMQ{Families, Schedules, or Keynotes Problem?}
    FAM1[Check parameter assignments\n- Reload family with Overwrite Parameters]
    FAM2{Resolved?}
    FAM3[Audit model\n- Check for corrupt/duplicate families]
    FAM4[Consult BIM manager or restore from backup]
    KB[Check Autodesk Knowledge Base or Contact Support]
    DONE([Issue Resolved!])

    Start --> GFXQ
    GFXQ -- Yes --> GFX1 --> GFX2
    GFX2 -- Yes --> DONE
    GFX2 -- No --> GFX3 --> GFX4
    GFX4 -- Yes --> DONE
    GFX4 -- No --> GFX5 --> GFX6
    GFX6 -- Yes --> DONE
    GFX6 -- No --> GFX7
    GFXQ -- No --> PERFQ
    PERFQ -- Yes --> PERF1 --> PERF2 --> PERF3 --> PERF4
    PERF4 -- Yes --> DONE
    PERF4 -- No --> PERF5
    PERFQ -- No --> LINKQ
    LINKQ -- Yes --> LINK1 --> LINK2 --> LINK3
    LINK3 -- Yes --> DONE
    LINK3 -- No --> LINK4 --> LINK5
    LINKQ -- No --> SPQ
    SPQ -- Yes --> SP1 --> SP2
    SP2 -- Yes --> DONE
    SP2 -- No --> SP3 --> SP4
    SPQ -- No --> VISQ
    VISQ -- Yes --> VIS1 --> VIS2 --> VIS3
    VIS3 -- Yes --> DONE
    VIS3 -- No --> VIS4 --> VIS5
    VISQ -- No --> FAMQ
    FAMQ -- Yes --> FAM1 --> FAM2
    FAM2 -- Yes --> DONE
    FAM2 -- No --> FAM3 --> FAM4
    FAMQ -- No --> KB
```

---

**How to Use:**  

- Start at the top and follow the questions down the flowchart.
- At each decision point, follow the instructions in the relevant box.
- If your issue is resolved, stop. If not, continue to the next suggested step or escalate.

---
