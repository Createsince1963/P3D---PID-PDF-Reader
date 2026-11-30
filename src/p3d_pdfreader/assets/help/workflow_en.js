/* Erzeugt von tools/make_help_workflow.py - nicht von Hand bearbeiten. */
const WF_EN = [
 {
  "id": "overview",
  "title": "Overview – the main window",
  "intro": "This is how the window is laid out. The ribbon groups follow the work steps; a click on a dark blue group heading folds a group or unfolds it.",
  "figs": [
   {
    "img": "img/en/wf_overview.png",
    "w": 2300,
    "h": 1180,
    "caption": "Main window with sample PDFs",
    "marks": [
     {
      "rect": [
       0.35,
       4.07,
       18.74,
       1.61
      ],
      "pin": [
       0.35,
       4.07
      ],
      "title": "Ribbon: Project",
      "text": "Choose project, project mode, pipe lines, project definitions, paths, settings."
     },
     {
      "rect": [
       19.48,
       4.07,
       9.35,
       1.61
      ],
      "pin": [
       19.48,
       4.07
      ],
      "title": "Ribbon: 1 Import",
      "text": "Read PDFs and import the Excel list for the data link."
     },
     {
      "rect": [
       29.22,
       4.07,
       12.74,
       1.61
      ],
      "pin": [
       29.22,
       4.07
      ],
      "title": "Ribbon: 2 View",
      "text": "Switch sheets, viewer on the 2nd monitor, table preview."
     },
     {
      "rect": [
       42.35,
       4.07,
       24.65,
       1.61
      ],
      "pin": [
       42.35,
       4.07
      ],
      "title": "Ribbon: 3 Check",
      "text": "Occurrences, filters, edit table, save review."
     },
     {
      "rect": [
       67.39,
       4.07,
       10.57,
       1.61
      ],
      "pin": [
       67.39,
       4.07
      ],
      "title": "Ribbon: 4 Review / Redline",
      "text": "Create Redline PDF and review Excel."
     },
     {
      "rect": [
       78.35,
       4.07,
       5.96,
       1.61
      ],
      "pin": [
       78.35,
       4.07
      ],
      "title": "Ribbon: 5 Export",
      "text": "All files and tags as Excel or CSV."
     },
     {
      "rect": [
       84.7,
       4.07,
       6.65,
       1.61
      ],
      "pin": [
       84.7,
       4.07
      ],
      "title": "Ribbon: Help",
      "text": "This manual, About and Language (default: English)."
     },
     {
      "rect": [
       91.74,
       4.07,
       1.96,
       1.61
      ],
      "pin": [
       91.74,
       4.07
      ],
      "title": "Ribbon: Admin",
      "text": "Password protected: licence, access, locks, web server."
     },
     {
      "rect": [
       0.04,
       14.49,
       99.91,
       3.64
      ],
      "pin": [
       0.04,
       14.49
      ],
      "title": "Header band",
      "text": "Project, source, number of PDFs, tags, errors and (project mode) deviations."
     },
     {
      "rect": [
       0.48,
       18.81,
       99.04,
       28.73
      ],
      "pin": [
       3.02,
       18.81
      ],
      "title": "Table 1 – Files",
      "text": "One row per PDF with title block values. Selecting a row loads tags and PDF."
     },
     {
      "rect": [
       0.48,
       47.97,
       49.43,
       49.75
      ],
      "pin": [
       0.48,
       47.97
      ],
      "title": "Table 2 – Tags of the selected PDF",
      "text": "All tags with count, pages, review columns and – with a data link – columns from the Excel list."
     },
     {
      "rect": [
       50.13,
       47.97,
       49.39,
       49.75
      ],
      "pin": [
       50.13,
       47.97
      ],
      "title": "PDF viewer",
      "text": "Page with coloured frames at the occurrences; clicking a tag zooms to it."
     }
    ]
   }
  ]
 },
 {
  "id": "project",
  "title": "Set up the project",
  "intro": "Once per project: choose the project and switch project mode on if needed. Without a project the tool works in standard mode with the tag patterns.",
  "figs": [
   {
    "img": "img/en/wf_project.png",
    "w": 451,
    "h": 104,
    "caption": "Ribbon, group “Project”",
    "marks": [
     {
      "rect": [
       11.53,
       26.92,
       10.64,
       65.38
      ],
      "pin": [
       11.53,
       26.92
      ],
      "title": "Choose project",
      "text": "Create, open or take over a project from P3D Tag Compliance (pidtag_project.db is only read)."
     },
     {
      "rect": [
       22.62,
       26.92,
       13.08,
       65.38
      ],
      "pin": [
       22.62,
       26.92
      ],
      "title": "Project mode on/off",
      "text": "Checks every tag against the project definitions. On = green icon; the columns “Project check” and “Project note” appear."
     },
     {
      "rect": [
       36.14,
       26.92,
       11.75,
       65.38
      ],
      "pin": [
       36.14,
       26.92
      ],
      "title": "Pipe lines on/off",
      "text": "Include pipe line numbers in the tag list; switching reads the PDFs again."
     },
     {
      "rect": [
       48.34,
       26.92,
       16.41,
       65.38
      ],
      "pin": [
       48.34,
       26.92
      ],
      "title": "Project definitions …",
      "text": "Edit code lists, lists, tag structures and check rules in the tile editor; Excel export/import."
     },
     {
      "rect": [
       65.19,
       26.92,
       8.87,
       65.38
      ],
      "pin": [
       65.19,
       26.92
      ],
      "title": "Paths",
      "text": "Set the source folders (for “Scan source folders”) and the export folder."
     },
     {
      "rect": [
       74.5,
       26.92,
       11.53,
       65.38
      ],
      "pin": [
       74.5,
       26.92
      ],
      "title": "Tag patterns",
      "text": "Open tag_patterns.json: recognition patterns per tag type."
     },
     {
      "rect": [
       86.47,
       26.92,
       11.31,
       65.38
      ],
      "pin": [
       86.47,
       26.92
      ],
      "title": "Settings",
      "text": "Review layer in PDF (Redline comments on a separate PDF layer)."
     }
    ]
   }
  ]
 },
 {
  "id": "paths",
  "title": "Set the paths",
  "intro": "Set once: where the PDFs are and where the output goes.",
  "figs": [
   {
    "img": "img/en/wf_paths.png",
    "w": 720,
    "h": 460,
    "caption": "Project › Paths",
    "marks": [
     {
      "rect": [
       0.0,
       0.0,
       100.0,
       50.0
      ],
      "pin": [
       0.0,
       0.0
      ],
      "title": "Source and export folders",
      "text": "Add or remove source folders and choose the export folder. “Scan source folders” (F5) reads the source folders."
     }
    ]
   }
  ]
 },
 {
  "id": "read",
  "title": "Read PDFs",
  "intro": "Read the PDF plots. Table 1 then has one row per PDF; the first PDF is selected and shown.",
  "figs": [
   {
    "img": "img/en/wf_read.png",
    "w": 235,
    "h": 104,
    "caption": "Ribbon, group “1 Import”",
    "marks": [
     {
      "rect": [
       4.26,
       26.92,
       29.79,
       65.38
      ],
      "pin": [
       4.26,
       26.92
      ],
      "title": "Scan source folders",
      "text": "Read all PDFs in the source folders (see “Paths”) including subfolders. Key F5. A progress window shows the state."
     },
     {
      "rect": [
       34.89,
       26.92,
       22.13,
       65.38
      ],
      "pin": [
       34.89,
       26.92
      ],
      "title": "Open folder …",
      "text": "Read any folder containing PDF plots."
     },
     {
      "rect": [
       57.87,
       26.92,
       17.87,
       65.38
      ],
      "pin": [
       57.87,
       26.92
      ],
      "title": "Open files …",
      "text": "Choose individual PDF files."
     },
     {
      "rect": [
       76.6,
       26.92,
       19.15,
       65.38
      ],
      "pin": [
       76.6,
       26.92
      ],
      "title": "Import list",
      "text": "Import an Excel list for the data link – see step 3."
     }
    ]
   },
   {
    "img": "img/en/wf_files.png",
    "w": 2286,
    "h": 347,
    "caption": "Table 1 – Files after reading",
    "marks": [
     {
      "rect": [
       24.72,
       2.31,
       15.49,
       7.78
      ],
      "pin": [
       24.72,
       2.31
      ],
      "title": "Sheet filter",
      "text": "Searches all columns of the file list."
     },
     {
      "rect": [
       2.1,
       2.59,
       3.94,
       7.2
      ],
      "pin": [
       2.1,
       2.59
      ],
      "title": "Select all",
      "text": "Select all PDFs, e.g. for the review."
     },
     {
      "rect": [
       6.21,
       2.59,
       5.91,
       7.2
      ],
      "pin": [
       6.21,
       2.59
      ],
      "title": "Review selected …",
      "text": "Redline and review Excel for the selected PDFs (step 6)."
     },
     {
      "rect": [
       1.49,
       12.39,
       98.25,
       21.61
      ],
      "pin": [
       9.12,
       12.39
      ],
      "title": "Column header with filter row",
      "text": "Click sorts, the field below filters, double-click in the field picks values. Right-click: column menu."
     },
     {
      "rect": [
       1.49,
       34.01,
       98.25,
       20.46
      ],
      "pin": [
       1.49,
       34.01
      ],
      "title": "Choose a PDF",
      "text": "Click a row: tag table and viewer show this PDF. Select several with Ctrl or Shift click."
     },
     {
      "rect": [
       0.17,
       91.07,
       17.76,
       7.78
      ],
      "pin": [
       0.17,
       91.07
      ],
      "title": "Table view",
      "text": "Save, load, reset the view; the slider on the right zooms."
     },
     {
      "rect": [
       18.11,
       91.07,
       21.52,
       7.78
      ],
      "pin": [
       18.11,
       91.07
      ],
      "title": "Tag table filter",
      "text": "Searches all columns of the tags of the selected PDF."
     }
    ]
   }
  ]
 },
 {
  "id": "import",
  "title": "Import an Excel list (data link)",
  "intro": "Optional: read an Excel list – e.g. the instrument master list – and shape it into a suitable import list in the tile editor (full window); then set the two key columns.",
  "figs": [
   {
    "img": "img/en/wf_import.png",
    "w": 1711,
    "h": 900,
    "caption": "Import list › Import Excel list … – tile editor in full window (sample list)",
    "marks": [
     {
      "rect": [
       9.23,
       0.67,
       37.52,
       2.89
      ],
      "pin": [
       9.23,
       0.67
      ],
      "title": "Source",
      "text": "Selected Excel file and sheet (the sheet “Gesamtliste” is suggested)."
     },
     {
      "rect": [
       46.99,
       0.67,
       6.25,
       2.89
      ],
      "pin": [
       46.99,
       0.67
      ],
      "title": "Other Excel list …",
      "text": "Read another file or sheet; the adjustment and the data links are applied to it."
     },
     {
      "rect": [
       60.55,
       0.67,
       6.72,
       2.89
      ],
      "pin": [
       60.55,
       0.67
      ],
      "title": "Save / load adjustment",
      "text": "Save all steps as a file and apply them to the next version of the list."
     },
     {
      "rect": [
       67.5,
       0.67,
       5.73,
       2.89
      ],
      "pin": [
       67.5,
       0.67
      ],
      "title": "Save as Excel …",
      "text": "Save the adjusted list as a compatible Excel file."
     },
     {
      "rect": [
       9.88,
       4.0,
       15.2,
       3.0
      ],
      "pin": [
       12.42,
       4.0
      ],
      "title": "Data link 1 → table 1 (Files)",
      "text": "Column of the list holding the drawing number, e.g. “P&ID No.”."
     },
     {
      "rect": [
       34.89,
       4.0,
       15.2,
       3.0
      ],
      "pin": [
       34.89,
       4.0
      ],
      "title": "Data link 2 → table 2 (Tags)",
      "text": "Column of the list holding the tag, e.g. “Tag”."
     },
     {
      "rect": [
       0.47,
       7.67,
       84.8,
       10.44
      ],
      "pin": [
       0.47,
       7.67
      ],
      "title": "Area 1: tile editor ribbon",
      "text": "Home / Transform / Add column: undo, hide, export yes/no, group, split, replace, if-then …"
     },
     {
      "rect": [
       0.47,
       18.11,
       84.8,
       27.33
      ],
      "pin": [
       0.47,
       18.11
      ],
      "title": "Tiles = columns",
      "text": "Drag = move, double-click = rename, a tile in “Not exported” is not handed over."
     },
     {
      "rect": [
       85.97,
       0.0,
       14.03,
       97.78
      ],
      "pin": [
       85.97,
       0.0
      ],
      "title": "Area 2: side panel",
      "text": "Active tile, group and history of all steps (collapsible, can be detached as a window)."
     },
     {
      "rect": [
       2.22,
       49.67,
       17.48,
       8.33
      ],
      "pin": [
       2.22,
       49.67
      ],
      "title": "Area 3: data table",
      "text": "The list as it will be handed over. Right-click a column header to set it as data link 1/2 – set columns turn dark green."
     },
     {
      "rect": [
       79.78,
       0.67,
       5.49,
       2.89
      ],
      "pin": [
       79.78,
       0.67
      ],
      "title": "Apply and link",
      "text": "Saves list and adjustment and hands them to the tool."
     }
    ]
   }
  ]
 },
 {
  "id": "link",
  "title": "Set the data link field in the tables",
  "intro": "Set one field per table that matches the list. As soon as data link and field are set, the list columns appear. Matching ignores case; without an exact hit the ending after a hyphen counts (“203-17-TI-300” ↔ “TI-300”).",
  "figs": [
   {
    "img": "img/en/wf_link_fields.png",
    "w": 2286,
    "h": 607,
    "caption": "Data link fields set: headers dark green, list columns appended",
    "marks": [
     {
      "rect": [
       13.6,
       7.08,
       8.49,
       12.36
      ],
      "pin": [
       13.6,
       7.08
      ],
      "title": "Data link field, table 1",
      "text": "Right-click “Drawing no.” › set as data link field – the header turns dark green."
     },
     {
      "rect": [
       6.08,
       73.97,
       8.31,
       12.36
      ],
      "pin": [
       6.08,
       73.97
      ],
      "title": "Data link field, table 2",
      "text": "Right-click “Tag” › set as data link field."
     },
     {
      "rect": [
       21.43,
       73.97,
       27.87,
       12.36
      ],
      "pin": [
       21.43,
       73.97
      ],
      "title": "Columns from the list",
      "text": "“Data link hit” (0 = tag missing in the list) and all handed-over list columns; identical names get “ (Liste)”. Move columns to the front with right-click › Columns … if needed."
     }
    ]
   },
   {
    "img": "img/en/wf_link_menu.png",
    "w": 238,
    "h": 196,
    "caption": "Right-click on a column header (section with the data link entries)",
    "marks": [
     {
      "rect": [
       1.26,
       1.53,
       97.06,
       11.73
      ],
      "pin": [
       1.26,
       1.53
      ],
      "title": "Remove data link field",
      "text": "Appears on the field that is set."
     },
     {
      "rect": [
       1.26,
       25.0,
       97.06,
       11.73
      ],
      "pin": [
       1.26,
       25.0
      ],
      "title": "Set as data link field",
      "text": "On another base column: makes it the data link field."
     },
     {
      "rect": [
       1.26,
       13.27,
       97.06,
       11.73
      ],
      "pin": [
       13.03,
       13.27
      ],
      "title": "Data link: import table …",
      "text": "Opens the import table in the tile editor."
     }
    ]
   }
  ]
 },
 {
  "id": "listcheck",
  "title": "Compare PDF tags with the list",
  "intro": "After setting the data link fields: look at the hits, choose the direction and open the check sheet.",
  "figs": [
   {
    "img": "img/en/wf_listcheck.png",
    "w": 1145,
    "h": 520,
    "caption": "Tag table toolbars: matching with the import list",
    "marks": [
     {
      "rect": [
       72.66,
       1.54,
       10.83,
       4.81
      ],
      "pin": [
       72.66,
       1.54
      ],
      "title": "Import columns",
      "text": "Show or hide the list columns."
     },
     {
      "rect": [
       83.84,
       1.54,
       8.47,
       4.81
      ],
      "pin": [
       83.84,
       1.54
      ],
      "title": "Import list",
      "text": "Remove link, re-import, edit or remove the list."
     },
     {
      "rect": [
       0.79,
       7.12,
       8.12,
       4.81
      ],
      "pin": [
       0.79,
       7.12
      ],
      "title": "Matching",
      "text": "Choose the direction: PDF → list, list → PDF or both. Missing values = “n.a.”."
     },
     {
      "rect": [
       42.79,
       20.19,
       10.13,
       14.42
      ],
      "pin": [
       42.79,
       20.19
      ],
      "title": "Data link hit",
      "text": "0 = tag missing in the list. The hyphen between code and number does not count (FV-501 matches FV501)."
     }
    ]
   },
   {
    "img": "img/en/wf_listcheck_ribbon.png",
    "w": 587,
    "h": 104,
    "caption": "Ribbon, group “3 Check”",
    "marks": [
     {
      "rect": [
       65.76,
       26.92,
       10.56,
       65.38
      ],
      "pin": [
       65.76,
       26.92
      ],
      "title": "Review import list",
      "text": "Sheet with the check result over all PDFs."
     }
    ]
   },
   {
    "img": "img/en/wf_listcheck_sheet.png",
    "w": 1300,
    "h": 520,
    "caption": "Sheet “Review import list”",
    "marks": [
     {
      "rect": [
       0.31,
       0.77,
       99.69,
       8.27
      ],
      "pin": [
       0.31,
       0.77
      ],
      "title": "Counts",
      "text": "Number per check result."
     },
     {
      "rect": [
       3.77,
       31.35,
       20.0,
       23.08
      ],
      "pin": [
       3.77,
       31.35
      ],
      "title": "Check result per row",
      "text": "OK, Not in list, Missing in PDF, Drawing not scanned."
     }
    ]
   }
  ]
 },
 {
  "id": "types",
  "title": "Choose check types (pre-filter)",
  "intro": "Before checking, decide whether everything or only e.g. Equipment or Instrument is checked. The filter also applies to Redline, review Excel, bulk and export.",
  "figs": [
   {
    "img": "img/en/wf_types_ribbon.png",
    "w": 587,
    "h": 104,
    "caption": "Ribbon, group “3 Check”",
    "marks": [
     {
      "rect": [
       1.7,
       26.92,
       15.84,
       65.38
      ],
      "pin": [
       1.7,
       26.92
      ],
      "title": "Check types",
      "text": "Opens the option table."
     }
    ]
   },
   {
    "img": "img/en/wf_types_dialog.png",
    "w": 640,
    "h": 460,
    "caption": "Option table “Check types” (example: Instrument only)",
    "marks": [
     {
      "rect": [
       2.03,
       14.35,
       9.38,
       39.13
      ],
      "pin": [
       2.03,
       14.35
      ],
      "title": "Check mark per type",
      "text": "Only checked types are checked and written out."
     },
     {
      "rect": [
       11.41,
       14.35,
       55.31,
       6.52
      ],
      "pin": [
       11.41,
       14.35
      ],
      "title": "Double-click a row",
      "text": "Checks only this type."
     },
     {
      "rect": [
       66.72,
       7.17,
       15.62,
       7.17
      ],
      "pin": [
       66.72,
       7.17
      ],
      "title": "Number of tags and PDFs",
      "text": "How often the type occurs in the scanned PDFs."
     },
     {
      "rect": [
       1.72,
       91.96,
       96.56,
       5.65
      ],
      "pin": [
       1.72,
       91.96
      ],
      "title": "OK",
      "text": "Applies the selection; the header band names the checked types."
     }
    ]
   }
  ]
 },
 {
  "id": "check",
  "title": "View and check",
  "intro": "Choose a PDF in table 1, go through the tags, check the occurrences in the viewer and enter the review.",
  "figs": [
   {
    "img": "img/en/wf_check_ribbon.png",
    "w": 889,
    "h": 104,
    "caption": "Ribbon, groups “2 View” and “3 Check”",
    "marks": [
     {
      "rect": [
       8.21,
       26.92,
       5.4,
       65.38
      ],
      "pin": [
       8.21,
       26.92
      ],
      "title": "All tags",
      "text": "Sheet with the tags of all PDFs."
     },
     {
      "rect": [
       13.84,
       26.92,
       8.1,
       65.38
      ],
      "pin": [
       13.84,
       26.92
      ],
      "title": "Viewer 2nd monitor",
      "text": "PDF viewer in its own window."
     },
     {
      "rect": [
       53.32,
       26.92,
       7.31,
       65.38
      ],
      "pin": [
       53.32,
       26.92
      ],
      "title": "Next occurrence",
      "text": "Next occurrence of the selected tag (F3, back: Shift+F3)."
     },
     {
      "rect": [
       60.85,
       26.92,
       6.52,
       65.38
      ],
      "pin": [
       60.85,
       26.92
      ],
      "title": "Duplicate tags only",
      "text": "Only tags occurring more than once (yellow)."
     },
     {
      "rect": [
       67.6,
       26.92,
       9.56,
       65.38
      ],
      "pin": [
       67.6,
       26.92
      ],
      "title": "Project deviations only",
      "text": "Only tags with a finding (project mode)."
     },
     {
      "rect": [
       89.31,
       26.92,
       4.5,
       65.38
      ],
      "pin": [
       89.31,
       26.92
      ],
      "title": "Edit table",
      "text": "Unlock the review columns."
     },
     {
      "rect": [
       94.04,
       26.92,
       4.84,
       65.38
      ],
      "pin": [
       94.04,
       26.92
      ],
      "title": "Save review",
      "text": "Save the review entries (Ctrl+S)."
     }
    ]
   },
   {
    "img": "img/en/wf_check.png",
    "w": 2286,
    "h": 595,
    "caption": "Tag table with toolbar and PDF viewer",
    "marks": [
     {
      "rect": [
       2.1,
       1.34,
       7.26,
       4.2
      ],
      "pin": [
       2.1,
       1.34
      ],
      "title": "Take over from PDF scan",
      "text": "Append author, checked, rev … from the title block as columns."
     },
     {
      "rect": [
       9.54,
       1.34,
       4.37,
       4.2
      ],
      "pin": [
       9.54,
       1.34
      ],
      "title": "Autofill OK",
      "text": "All OK tags: review = OK, user, date; empty WPO = checked."
     },
     {
      "rect": [
       14.09,
       1.34,
       2.89,
       4.2
      ],
      "pin": [
       14.09,
       1.34
      ],
      "title": "Edit",
      "text": "Enter review, change, new value, remark, WPO (date/user automatically)."
     },
     {
      "rect": [
       17.15,
       1.34,
       3.06,
       4.2
      ],
      "pin": [
       17.15,
       1.34
      ],
      "title": "Save",
      "text": "Save the review entries of this PDF."
     },
     {
      "rect": [
       20.69,
       1.34,
       5.34,
       4.2
      ],
      "pin": [
       20.69,
       1.34
      ],
      "title": "Duplicates only",
      "text": "Only tags that occur more than once in the PDF."
     },
     {
      "rect": [
       31.71,
       1.34,
       4.51,
       4.2
      ],
      "pin": [
       31.71,
       1.34
      ],
      "title": "Reset filters",
      "text": "Remove all filters of the tag table."
     },
     {
      "rect": [
       6.74,
       6.22,
       4.51,
       4.2
      ],
      "pin": [
       6.74,
       6.22
      ],
      "title": "Occurrence",
      "text": "Jump to the next occurrence (◀ back)."
     },
     {
      "rect": [
       11.72,
       6.22,
       3.15,
       4.2
      ],
      "pin": [
       24.45,
       6.22
      ],
      "title": "Excel",
      "text": "Save the tag table as Excel (with list columns)."
     },
     {
      "rect": [
       15.05,
       6.22,
       3.72,
       4.2
      ],
      "pin": [
       27.78,
       6.22
      ],
      "title": "Preview",
      "text": "Look at the Excel export first."
     },
     {
      "rect": [
       1.49,
       30.25,
       47.81,
       11.93
      ],
      "pin": [
       1.49,
       30.25
      ],
      "title": "Click a tag",
      "text": "Marks the tag in the viewer and zooms to it; yellow rows = duplicate tags."
     },
     {
      "rect": [
       50.13,
       0.67,
       49.69,
       5.21
      ],
      "pin": [
       50.13,
       0.67
      ],
      "title": "Viewer toolbar",
      "text": "Fit, zoom, rotate, monochrome, pages, occurrences, Redline, open PDF, 2nd monitor."
     },
     {
      "rect": [
       50.13,
       12.44,
       49.69,
       86.89
      ],
      "pin": [
       50.13,
       12.44
      ],
      "title": "PDF view",
      "text": "Frame green = correct, red = faulty, yellow = duplicate. Mouse wheel zooms, double-click fits."
     }
    ]
   }
  ]
 },
 {
  "id": "twotag",
  "title": "Duplicate tags in the database (2TAG)",
  "intro": "If a tag exists twice in Plant 3D, the database value (PI-100?) does not match the PDF (PI-100). 2TAG closes this gap and points it out.",
  "figs": [
   {
    "img": "img/en/wf_twotag.png",
    "w": 1145,
    "h": 520,
    "caption": "2TAG switched on",
    "marks": [
     {
      "rect": [
       6.2,
       13.85,
       6.38,
       4.81
      ],
      "pin": [
       6.2,
       13.85
      ],
      "title": "Switch 2TAG on",
      "text": "Plant 3D writes tags created twice into the database with a trailing “?”. With 2TAG these rows are linked too."
     },
     {
      "rect": [
       12.14,
       34.62,
       16.51,
       4.23
      ],
      "pin": [
       12.14,
       34.62
      ],
      "title": "Light yellow tag cell",
      "text": "“Multi tag entry in project”: the tooltip names the other P&ID. Counts under “Deviations only”."
     },
     {
      "rect": [
       42.79,
       20.19,
       10.13,
       14.42
      ],
      "pin": [
       42.79,
       20.19
      ],
      "title": "Hits",
      "text": "Shows both list rows (with and without “?”)."
     }
    ]
   }
  ]
 },
 {
  "id": "multitag",
  "title": "Comment duplicate tags in the PDF",
  "intro": "Look at the entries, move them if needed and create the commented copy. The original stays unchanged.",
  "figs": [
   {
    "img": "img/en/wf_multitag_bar.png",
    "w": 1145,
    "h": 150,
    "caption": "Toolbar “Multi Tag” above the tag table",
    "marks": [
     {
      "rect": [
       12.93,
       48.0,
       9.96,
       16.67
      ],
      "pin": [
       12.93,
       48.0
      ],
      "title": "Multi tag PDF",
      "text": "Copy of the PDF (selected or all) with a red entry at every duplicate tag."
     },
     {
      "rect": [
       23.23,
       48.0,
       9.43,
       16.67
      ],
      "pin": [
       23.23,
       48.0
      ],
      "title": "Review table",
      "text": "Appends pages with all review points (columns as in the tag table)."
     }
    ]
   },
   {
    "img": "img/en/wf_multitag_viewer.png",
    "w": 1144,
    "h": 595,
    "caption": "PDF viewer with “Edit comments”",
    "marks": [
     {
      "rect": [
       6.21,
       7.23,
       10.49,
       4.2
      ],
      "pin": [
       6.21,
       7.23
      ],
      "title": "Edit comments",
      "text": "Shows the red entries on top of the PDF."
     },
     {
      "rect": [
       37.41,
       25.38,
       25.35,
       13.61
      ],
      "pin": [
       37.41,
       25.38
      ],
      "title": "Drag an entry",
      "text": "Move it with the mouse; right-click resets the position. Applies to the multi tag PDF."
     },
     {
      "rect": [
       27.53,
       1.34,
       9.88,
       4.2
      ],
      "pin": [
       27.53,
       1.34
      ],
      "title": "Monochrome",
      "text": "When on, the written PDF is black and white too; review elements stay coloured."
     }
    ]
   }
  ]
 },
 {
  "id": "review",
  "title": "Create review and Redline",
  "intro": "Write the results as Redline PDF and review Excel – for the selected PDF or many PDFs at once.",
  "figs": [
   {
    "img": "img/en/wf_review_ribbon.png",
    "w": 263,
    "h": 104,
    "caption": "Ribbon, group “4 Review / Redline”",
    "marks": [
     {
      "rect": [
       3.8,
       26.92,
       34.6,
       65.38
      ],
      "pin": [
       3.8,
       26.92
      ],
      "title": "Review selection/bulk …",
      "text": "Redline and review Excel for selected or all PDFs."
     },
     {
      "rect": [
       39.16,
       26.92,
       28.14,
       65.38
      ],
      "pin": [
       39.16,
       26.92
      ],
      "title": "Redline PDF, selected PDF",
      "text": "Copy of the PDF with frames, item no. and comments (the table filter applies)."
     },
     {
      "rect": [
       68.06,
       26.92,
       28.14,
       65.38
      ],
      "pin": [
       68.06,
       26.92
      ],
      "title": "Review Excel, selected PDF",
      "text": "Excel with one row per occurrence and check status."
     }
    ]
   },
   {
    "img": "img/en/wf_review_dialog.png",
    "w": 560,
    "h": 440,
    "caption": "Review selection/bulk …",
    "marks": [
     {
      "rect": [
       1.96,
       15.91,
       96.07,
       26.82
      ],
      "pin": [
       1.96,
       15.91
      ],
      "title": "PDFs",
      "text": "Selected or all scanned PDFs."
     },
     {
      "rect": [
       3.75,
       49.09,
       92.5,
       4.09
      ],
      "pin": [
       3.75,
       49.09
      ],
      "title": "Redline PDF per PDF",
      "text": "Colours as in the viewer."
     },
     {
      "rect": [
       3.75,
       54.55,
       92.5,
       4.09
      ],
      "pin": [
       8.75,
       54.55
      ],
      "title": "Multi tag PDF per PDF",
      "text": "Red entry above every duplicate tag (needs data link 2)."
     },
     {
      "rect": [
       3.75,
       65.45,
       92.5,
       4.09
      ],
      "pin": [
       3.75,
       65.45
      ],
      "title": "Review Excel per PDF",
      "text": "Item no., comment, check status, remark."
     },
     {
      "rect": [
       3.75,
       70.91,
       92.5,
       4.09
      ],
      "pin": [
       8.75,
       70.91
      ],
      "title": "Review Excel total",
      "text": "One workbook over all chosen PDFs."
     },
     {
      "rect": [
       15.89,
       81.82,
       63.57,
       6.14
      ],
      "pin": [
       15.89,
       81.82
      ],
      "title": "Target folder",
      "text": "Where the files are written; optionally a subfolder with time stamp."
     },
     {
      "rect": [
       1.96,
       91.59,
       96.07,
       5.91
      ],
      "pin": [
       1.96,
       91.59
      ],
      "title": "Start review",
      "text": "Creates the output; the original PDFs stay unchanged."
     }
    ]
   }
  ]
 },
 {
  "id": "preview",
  "title": "Preview the Excel export",
  "intro": "For all other tables: right-click the Excel icon in the corner › view preview.",
  "figs": [
   {
    "img": "img/en/wf_preview_bar.png",
    "w": 1145,
    "h": 150,
    "caption": "Tag table toolbar",
    "marks": [
     {
      "rect": [
       30.04,
       24.67,
       7.42,
       16.67
      ],
      "pin": [
       30.04,
       24.67
      ],
      "title": "Preview",
      "text": "Shows the Excel export first."
     },
     {
      "rect": [
       23.41,
       24.67,
       6.29,
       16.67
      ],
      "pin": [
       23.41,
       24.67
      ],
      "title": "Excel",
      "text": "Save directly, without preview."
     }
    ]
   },
   {
    "img": "img/en/wf_preview_dialog.png",
    "w": 1100,
    "h": 520,
    "caption": "Preview of the Excel export",
    "marks": [
     {
      "rect": [
       1.0,
       5.96,
       98.0,
       85.77
      ],
      "pin": [
       1.0,
       5.96
      ],
      "title": "Table as in the file",
      "text": "Columns, order, widths and colours of the view."
     },
     {
      "rect": [
       1.0,
       92.88,
       98.0,
       5.0
      ],
      "pin": [
       1.0,
       92.88
      ],
      "title": "Save as Excel …",
      "text": "Saves the whole table (the preview shows at most 500 rows)."
     }
    ]
   }
  ]
 },
 {
  "id": "export",
  "title": "Export and pass on",
  "intro": "Export master lists or share the results via web server or offline report (Admin). Every table also has the Excel icon in its corner.",
  "figs": [
   {
    "img": "img/en/wf_export.png",
    "w": 373,
    "h": 104,
    "caption": "Ribbon, groups “5 Export”, “Help”, “Admin”",
    "marks": [
     {
      "rect": [
       2.68,
       26.92,
       12.6,
       65.38
      ],
      "pin": [
       2.68,
       26.92
      ],
      "title": "Export Excel …",
      "text": "Sheets “Dateien” and “Tags” over all PDFs."
     },
     {
      "rect": [
       15.82,
       26.92,
       11.53,
       65.38
      ],
      "pin": [
       15.82,
       26.92
      ],
      "title": "Export CSV …",
      "text": "Tags plus _Dateien.csv (separator ;)."
     },
     {
      "rect": [
       27.88,
       26.92,
       11.53,
       65.38
      ],
      "pin": [
       27.88,
       26.92
      ],
      "title": "Export folder",
      "text": "Open the folder with all output."
     },
     {
      "rect": [
       85.25,
       26.92,
       11.8,
       65.38
      ],
      "pin": [
       85.25,
       26.92
      ],
      "title": "Admin",
      "text": "Web server and offline report (see chapter “Admin”)."
     },
     {
      "rect": [
       41.82,
       26.92,
       12.87,
       65.38
      ],
      "pin": [
       41.82,
       26.92
      ],
      "title": "Manual",
      "text": "This manual."
     }
    ]
   }
  ]
 },
 {
  "id": "tables",
  "title": "Working with tables",
  "intro": "These controls apply to all tables of the tool.",
  "figs": [
   {
    "img": "img/en/wf_tables.png",
    "w": 1145,
    "h": 595,
    "caption": "Standard functions of every table",
    "marks": [
     {
      "rect": [
       0.52,
       17.65,
       2.45,
       12.61
      ],
      "pin": [
       0.52,
       17.65
      ],
      "title": "Excel icon",
      "text": "Click: save. Right-click: view preview."
     },
     {
      "rect": [
       12.14,
       17.65,
       16.59,
       12.61
      ],
      "pin": [
       12.14,
       17.65
      ],
      "title": "Column header",
      "text": "Click sorts, the field below filters, double-click in the field picks values, right-click opens the column menu."
     },
     {
      "rect": [
       2.97,
       30.25,
       27.95,
       15.46
      ],
      "pin": [
       2.97,
       30.25
      ],
      "title": "Select cells",
      "text": "Drag as in Excel; Ctrl+C copies, Ctrl+V pastes into review columns."
     },
     {
      "rect": [
       0.35,
       94.96,
       82.36,
       4.37
      ],
      "pin": [
       0.35,
       94.96
      ],
      "title": "Save the view",
      "text": "Save / Load / Reset Layout."
     }
    ]
   }
  ]
 },
 {
  "id": "admin",
  "title": "Admin: licence, locks, web server",
  "intro": "Administrators only: password-protected settings of this computer.",
  "figs": [
   {
    "img": "img/en/wf_admin_ribbon.png",
    "w": 65,
    "h": 104,
    "caption": "Ribbon, group “Admin”",
    "marks": [
     {
      "rect": [
       15.38,
       26.92,
       67.69,
       65.38
      ],
      "pin": [
       15.38,
       26.92
      ],
      "title": "Admin",
      "text": "Asks for the admin password and opens the dialog. The icon is green while the web server is running."
     }
    ]
   },
   {
    "img": "img/en/wf_admin_licence.png",
    "w": 860,
    "h": 560,
    "caption": "Tab “Licence”",
    "marks": [
     {
      "rect": [
       1.28,
       1.96,
       11.4,
       4.64
      ],
      "pin": [
       1.28,
       1.96
      ],
      "title": "Licence",
      "text": "Items per output run and optional time limit. Without an entry the full version applies."
     }
    ]
   },
   {
    "img": "img/en/wf_admin_areas.png",
    "w": 860,
    "h": 560,
    "caption": "Tab “Areas / functions”",
    "marks": [
     {
      "rect": [
       32.33,
       1.96,
       13.37,
       4.64
      ],
      "pin": [
       32.33,
       1.96
      ],
      "title": "Locks",
      "text": "Checked functions are greyed out and inactive, including keyboard shortcuts."
     }
    ]
   },
   {
    "img": "img/en/wf_admin_web.png",
    "w": 860,
    "h": 560,
    "caption": "Tab “Web server”",
    "marks": [
     {
      "rect": [
       45.7,
       1.96,
       11.4,
       4.64
      ],
      "pin": [
       45.7,
       1.96
      ],
      "title": "Web server",
      "text": "Server and HTTPS on/off, open in the browser, create the offline report."
     }
    ]
   }
  ]
 }
];
