# Understanding YAML Configuration for pyRevit Buttons

## Overview
Each button in pyRevit can have a configuration file (`config.yaml`) that defines its metadata, including description, tooltip, and other properties.

## Typical Structure
A basic `config.yaml` file for a pushbutton might look like:

```yaml
title: "Button Title"
tooltip: "This is the description/tooltip that appears in the documentation"
author: "Your Name"
context: zero-doc
help_url: "https://example.com/help"
