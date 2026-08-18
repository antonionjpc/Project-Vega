# Door Family Cutsheet (Plain-Language Guide)

A quick reference for anyone opening, editing, or swapping parts of a door
family in Revit — no scripting background required.

- **Part 1 — Common Use**: what you need to know just to read, place, and
  schedule these doors correctly.
- **Part 2 — Editing & Family Authoring**: what you need to know before you
  open the Family Editor and change something.

## Part 1 — Common Use

### The big idea

A door family is really a **host family** (the door opening you place in a
wall) that points to several **nested families** — smaller families loaded
inside it for the frame, the door panel, the hardware, and the swing symbol.
Changing "the door" usually means changing which nested family one of these
parameters points to, not editing the host family itself.

```mermaid
flowchart TB
    Host["Host Door Family<br/>e.g. 1FP-1-1.1"]
    Frame["Door Frame family<br/>08_DR-FR-1.1"]
    Panel["Door Panel family<br/>08_DR-FP-1 (flush) or 08_DR-FG-1 (glass)"]
    Hardware["Door Hardware family<br/>08_DR-HW-1.1"]
    Swing["Door Swing family<br/>08_DR-SW-1.1"]

    Host -->|"Door Frame" parameter| Frame
    Host -->|"Door Panel" parameter| Panel
    Host -->|"Door Hardware" parameter| Hardware
    Host -->|"Door Swing" parameter| Swing
```

*(Diagram source: `door-family-structure.mmd` in this folder — open it in
VS Code for a live preview, or export it to PNG for a printed cutsheet.)*

### Naming, at a glance

Each door **type** name follows this pattern:

`<Family Code>_<Panel Description> <Configuration>-<Width>"x<Height>" [<Rating>]`

Example: `1FP-1-1.1_Flush Panel Single Opening+Sidelite Lever-36"x96" 20MIN RATED`

### What each nested parameter actually does

| Parameter | What it controls | Example value |
| --- | --- | --- |
| Door Panel | Which door-leaf family is used (flush wood, full glass, etc.) | `'08_DR-FP-1 : 08_DR-FP-1'` |
| Door Frame | Which frame profile family is used | `'08_DR-FR-1.1 : 08_DR-FR-1.1'` |
| Door Hardware | Which hardware set is shown/scheduled | `'08_DR-HW-1.1 : 08_DR-HW-1.1'` |
| Door Swing | Which swing symbol displays in plan | `'08_DR-SW-1.1 : 90 Deg'` |

Each value is written as `'Family Name : Type Name'`. Both halves must exactly
match a family and type that are already loaded into the door family you're
editing — Revit looks them up by name, not by guessing.

### Fixed identity codes (don't hand-edit per type)

A few parameters are locked to a single code across all types by a formula,
so they always report the same value on the schedule:

| Parameter | Locked value |
| --- | --- |
| Frame Type | `FR-1.1` |
| Panel Type | `PL-1.1` |
| Hardware Type | `HW-1.1` |

### Common fields you'll see on every type

Plain-language grouping of the most common parameters, so you know where to
look when editing a type in the Family Types dialog:

- **Size** — Width, Height, Rough Width, Rough Height, Thickness,
  Width_Left Side (sidelite width).
- **Wall fit** — Wall Offset Left, Wall Offset Right, Trim Width.
- **Swing/clearance** — 3D Swing, Latch/Front/Hinge Approach (DR CLR).
- **Finishes** — Glazing Finish, Hardware Finish, Panel Finish, Frame Finish.
- **Schedule/identity text** — Description, Fire Rating, Manufacturer,
  Assembly Code, Keynote, Cost, Model, Type Comments.
- **Energy/IFC data** — Visual Light Transmittance, Solar Heat Gain
  Coefficient, Thermal Resistance (R), Heat Transfer Coefficient (U),
  Operation, Export Type to IFC As.
- **Read-only (reporting)** — Jamb Depth. This one is measured from geometry;
  don't try to type a value into it.

## Part 2 — Editing & Family Authoring

### How a nested family's parameters connect to the host

There are two separate mechanisms at play, and it's easy to mix them up:

1. **Which nested family loads** — the Door Panel/Frame/Hardware/Swing
   parameters above. This just points at a `Family : Type` pair.
2. **Whether a value on that nested instance shows up on the host** — this
   only happens if someone deliberately "associates" a host parameter to a
   matching parameter on the nested instance, from inside the host family
   editor (select the nested instance, click the small button next to the
   parameter value, choose **Associate Family Parameter**).

```mermaid
flowchart LR
    subgraph Host["Host Door Family"]
        HP["Host parameter<br/>e.g. Frame Finish"]
    end
    subgraph Nested["Nested Door Frame instance"]
        NP["Nested instance parameter<br/>e.g. Finish"]
    end
    HP -->|"Associate Family Parameter"| NP
```

*(Diagram source: `door-family-parameter-mapping.mmd` in this folder.)*

If a nested family's parameter is **not** associated this way, editing it
means opening that nested family directly — changing the host's parameter of
the same name (if one even exists) won't touch it.

### Type vs. instance parameters, in plain terms

- **Type parameter** — shared by every door placed using that exact type.
  Change it once, and it changes on every door of that type in the project.
  Most dimensions here are type parameters (Width, Height, Thickness) because
  a door's size defines the type.
- **Instance parameter** — can be different for each door you place, even if
  they're all the same type. Approach clearances, 3D Swing, and the
  Frame/Panel/Hardware Type text codes are instance parameters here, mainly
  so schedules can show per-instance info without forcing a new type.

Check the `instance:` value in an exported config, or the small icon next to
a parameter in the Family Types dialog, to know which one you're editing.

### Detail Level (Coarse / Medium / Fine)

Inside the family editor, each solid/void/nested instance has its own
**Visibility Settings** (right-click the geometry or use the ribbon button)
with checkboxes for Coarse, Medium, and Fine — this is where the family
declares what it's *capable* of showing at each detail level. Common practice
for door families:

- **Coarse** — simplified panel outline only; hide hardware and glazing bars.
- **Medium** — add panel lines/mullions.
- **Fine** — full detail, including hardware and glazing frame profiles.

Our project template controls which detail level a given view actually shows
through its **View Templates**, not by editing a view's own Detail
Level/Visibility settings directly. If hardware or glazing is missing or
cluttering a view, check (or ask the owner of) the View Template assigned to
that view first — don't override the view directly, since a template
reassignment or refresh will just override your override.

### Family subcategory assignments

Geometry inside a family should be assigned to a **subcategory** (Family
Category and Parameters, or per-solid Properties > Subcategory), not left on
the generic "Doors" category. Subcategories are what let line weight, line
color, and visibility be controlled independently later. Typical breakdown
for this family set:

- **Panel** — the door leaf geometry (flush or glazed).
- **Frame** / **Mullion** — frame and any glazing mullions.
- **Glass** — glazing lites, usually with a distinct line pattern/weight.
- **Hardware** — lockset/lever geometry, often hidden at Coarse detail.

As with Detail Level, actual line weight/visibility per subcategory in a
project view comes from that view's **View Template** (Object
Styles/Visibility-Graphics settings baked into the template), not from
per-view overrides. Get the subcategory assignment right in the family, then
raise any display issue with whoever maintains the View Templates rather than
overriding it view-by-view.

### Before you swap one nested family for another

Swapping, say, a flush panel for a full-glass panel is usually **not** a
simple one-parameter edit. The two panel families need to line up
geometrically (same jamb/head/hardware reference points) or Revit will report
broken dimensions after the swap. Check this first:

```mermaid
flowchart LR
    A["Pick new nested family<br/>e.g. full-glass door panel"] --> B["Open old and new family side-by-side"]
    B --> C["Run List Reference Planes on each"]
    C --> D{"Reference planes match?"}
    D -->|Yes| E["Update the parameter value<br/>and import the config"]
    D -->|No| F["Fix reference planes in the new family first"]
    F --> C
```

*(Diagram source: `door-family-swap-check.mmd` in this folder.)*

### Watch out for

- **Fire Rating on glazed doors:** a full-glass or full-lite door usually
  can't legitimately carry the same fire rating as a solid panel door unless
  it uses specific listed fire-rated glazing. Double-check with your specs
  before copying a "20 MIN" type over to a glass door.
- **Blank data types:** if a parameter shows an empty type when exported
  (Function, Wall Closure, Analytic Construction, Define Thermal Properties
  by), that's a sign it was never fully set up — confirm the correct data
  type before relying on it.

## Reference

### Tools that go with this cutsheet

- **Import Family Config** — applies a saved config to the door family you
  have open.
- **Export Family Config** — saves the current family's config so you can
  review or reuse it.
- **List Reference Planes** — compares two families' reference planes before
  you swap one nested family for another (see the swap-check diagram above).

### Adding photos/screenshots

Drop annotated screenshots (Family Types dialog, reference planes selected in
the Family Editor, etc.) in an `images/` subfolder next to this file and link
them here, e.g. `![Family Types dialog](images/family-types-dialog.png)`.
