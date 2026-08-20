# Door Family Cutsheet

A single reference for anyone opening, editing, or swapping parts of a corporate Revit door family. No scripting background required.

- **Part 1 — Common Use**: what you need to know to read, place, and schedule doors correctly.
- **Part 2 — Editing & Family Authoring**: what you need to know before opening the Family Editor.

---

## Part 1 — Common Use

### The big idea

A door family is a **host family** (the opening placed in a wall) that loads several **nested families** inside it — one each for the frame, door panel, hardware, swing symbol, and ADA approach-clearance annotation. "Changing the door" almost always means changing which nested family a parameter points to, not editing the host family directly.

![Door family system overview](images/door-family-system-overview.svg)

Each nested component is driven by a single `Family : Type` parameter on the host. All five must be loaded into the host family before they can be referenced.

### Naming, at a glance

Each door **type** name follows this pattern:

`<Family Code>_<Panel Description> <Configuration>-<Width>"x<Height>" [<Rating>]`

Example: `1FP-1-1.1_Flush Panel Single Opening+Sidelite Lever-36"x96" 20MIN RATED`

### What each nested parameter controls

| Parameter | What it controls | Example value |
| --- | --- | --- |
| Door Panel | Which door-leaf family is used (flush wood, full glass, etc.) | `'08_DR-FP-1 : 08_DR-FP-1'` |
| Door Frame | Which frame profile family is used | `'08_DR-FR-1.1 : 08_DR-FR-1.1'` |
| Door Hardware | Which hardware set is shown and scheduled | `'08_DR-HW-1.1 : 08_DR-HW-1.1'` |
| Door Swing | Which swing symbol displays in plan | `'08_DR-SW-1.1 : 90 Deg'` |
| ADA Clearance | Which approach-clearance annotation family is used | `'08_DR-ADA-1 : Latch Approach'` |

Each value is written as `'Family Name : Type Name'`. Both halves must exactly match a family and type already loaded into the host — Revit looks them up by name, not by guessing.

### Fixed identity codes (formula-locked — do not hand-edit per type)

| Parameter | Locked value |
| --- | --- |
| Frame Type | `FR-1.1` |
| Panel Type | `PL-1.1` |
| Hardware Type | `HW-1.1` |

### Common fields on every type

- **Size** — Width, Height, Rough Width, Rough Height, Thickness, Width_Left Side (sidelite width).
- **Wall fit** — Wall Offset Left, Wall Offset Right, Trim Width.
- **Swing/clearance** — 3D Swing, Latch/Front/Hinge Approach (DR CLR).
- **Finishes** — Glazing Finish, Hardware Finish, Panel Finish, Frame Finish.
- **Schedule/identity** — Description, Fire Rating, Manufacturer, Assembly Code, Keynote, Cost, Model, Type Comments.
- **Energy/IFC** — Visual Light Transmittance, Solar Heat Gain Coefficient, Thermal Resistance (R), Heat Transfer Coefficient (U), Operation, Export Type to IFC As.
- **Read-only (reporting)** — Jamb Depth. Measured from geometry; do not type a value into it.

### ADA approach clearances

The ADA clearance family is a nested annotation instance, not visible geometry — it shows the required maneuvering clearance zone in plan view only. It is driven by the **ADA Clearance** parameter the same way the swing symbol is driven by **Door Swing**. Types available correspond to ANSI/ADA clearance configurations (latch approach, hinge approach, front approach — each for push and pull).

Do not delete or override the ADA instance in individual placements. If a door is exempt from ADA requirements, set the parameter to the `None` type rather than removing the nested family.

---

## Part 2 — Editing & Family Authoring

### How a nested family's parameters connect to the host

There are two separate mechanisms — easy to mix up:

1. **Which nested family loads** — the five parameters above each point to a `Family : Type` pair.
2. **Whether a value on that nested instance surfaces on the host** — this only happens if someone deliberately "associates" a host parameter to the matching parameter on the nested instance, from inside the host family editor (select the nested instance → click the small button next to the parameter value → **Associate Family Parameter**).

![Door family parameter association](images/door-family-parameter-association.svg)

If a nested family's parameter is **not** associated this way, editing the host parameter of the same name (if one even exists) will not affect the nested instance. Open the nested family directly instead.

### Type vs. instance parameters

- **Type parameter** — shared by every door placed using that exact type. Change it once and it updates every placed instance of that type. Most dimensions (Width, Height, Thickness) are type parameters.
- **Instance parameter** — can differ for each placed door even within the same type. Approach clearances, 3D Swing, and the Frame/Panel/Hardware Type text codes are instance parameters so schedules can report per-door values without forcing a new type.

Check the `instance:` flag in an exported config, or the small icon next to a parameter in the Family Types dialog, to confirm which kind you are editing.

### Detail Level (Coarse / Medium / Fine)

Each nested instance carries its own **Visibility Settings** (right-click the geometry in the host family editor → Visibility Settings) declaring what it is capable of showing at each detail level:

- **Coarse** — simplified panel outline only; hardware and glazing bars hidden.
- **Medium** — panel lines and mullions added.
- **Fine** — full detail, including hardware profiles and glazing frames.

Actual detail level shown in a project view is controlled by the **View Template** assigned to that view — not by per-view overrides. If hardware or glazing is missing or cluttered, check the View Template first rather than overriding the view directly.

### Family subcategory assignments

All geometry inside a family must be assigned to a **subcategory** (Family Category and Parameters dialog, or per-solid Properties > Subcategory). Subcategories are what allow line weight, color, and visibility to be controlled independently per view. Required assignments for this family set:

- **Panel** — the door leaf geometry (flush or glazed).
- **Frame / Mullion** — frame profile and any glazing mullions.
- **Glass** — glazing lites (distinct line weight and pattern).
- **Hardware** — lockset/lever geometry, typically hidden at Coarse detail.

As with Detail Level, line weight and visibility per subcategory come from the View Template's Object Styles / Visibility-Graphics settings. Get the subcategory right in the family; raise display issues with whoever maintains the View Templates rather than overriding view-by-view.

### Before you swap one nested family for another

Swapping a flush panel for a full-glass panel is usually **not** a simple one-parameter edit. The replacement family must share the same reference plane structure as the original, or Revit will report broken dimensions after the swap.

![Door family swap check](images/door-family-swap-check.svg)

**Pre-swap checklist:**

1. Open the old and new families side by side.
2. Run **List Reference Planes** on each (tool included in this panel).
3. Confirm all named reference planes match in name and role.
4. Only then update the parameter and import the config.

If the reference planes do not align, fix the new family first.

**Also check for ADA clearance compatibility.** Different swing configurations require different ADA clearance types. When swapping a panel that changes the swing direction or latch side, update the ADA Clearance parameter type to match the new approach condition.

### Watch out for

- **Fire Rating on glazed doors** — a full-glass or full-lite door cannot carry the same fire rating as a solid panel door unless it uses specifically listed fire-rated glazing. Verify with the specs before copying a `20 MIN` type to a glass door.
- **Blank data types** — if Function, Wall Closure, Analytic Construction, or Define Thermal Properties By shows empty when exported, the parameter was never fully set up. Confirm the correct data type before relying on schedule output.
- **ADA clearance type mismatch** — latch-approach and hinge-approach clearances are not interchangeable. Always verify the ADA Clearance parameter type after any swing-side or configuration change.

---

## Reference

### Tools in this panel

- **Import Family Config** — applies a saved `.yaml` config to the door family you have open.
- **Export Family Config** — saves the current family's config for review, audit, or reuse.
- **List Reference Planes** — compares two families' reference planes before swapping a nested family.

### Adding screenshots

Drop annotated screenshots (Family Types dialog, reference planes, etc.) into the root-level `images/` folder under `Family Fixes.panel` and link them here, e.g. `![Family Types dialog](images/family-types-dialog.png)`.
