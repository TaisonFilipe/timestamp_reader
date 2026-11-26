# Google Takeout Forensic Timeline Tool

## 1. Project Overview

This Python-based tool was developed as part of a Digital Forensics investigation at Leeds Beckett University.

The purpose of the tool is to assist the examiner in reconstructing historical activity timelines from Google Takeout artefacts, particularly when investigating evidence obtained through a logical acquisition.

The tool is designed to complement existing forensic software, such as Autopsy and FTK Imager, rather than replace it.

## 2. Background

The evidence examined during the investigation was provided in AD1 format, containing a logical acquisition of a Google Takeout folder.

As access to the original file system metadata was limited, the examiner developed this tool to extract and organise historical timestamps embedded within the available digital artefacts.

## 3. Main Features

- Recursive examination of evidence directories.
- Extraction of historical activity timestamps.
- Timestamp normalisation to Coordinated Universal Time (UTC).
- Chronological organisation of recorded events.
- Identification of evidence sources.
- Interactive timeline visualisation.
- Filtering by date, category, keyword and evidence source.
- Temporal correlation of surrounding events.
- Export of results in CSV format.

## 4. Supported Evidence Formats

| Format | Purpose |
|---|---|
| HTML | Google My Activity records |
| JSON | Application installation and acquisition records |
| MBOX | Email messages and associated timestamps |
| CSV | Timeline analysis and visualisation |

The tool supports selected Google Takeout artefact structures and is not intended to process every possible file format.

## 5. Technologies Used

- Python
- Beautiful Soup
- Pandas
- Streamlit
- Plotly
- Python standard libraries

## 6. Installation

Clone the GitHub repository:

```bash
git clone <repository-url>
cd timeline
```

Create a Python virtual environment:

```bash
python3 -m venv .venv
```

Activate the virtual environment on macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## 7. Usage

### Extracting Timestamps

Run the following command, providing the path to the evidence directory:

```bash
python main.py "/path/to/evidence"
```

For example:

```bash
python main.py "/path/to/Google Takeout/My Activity"
```

The extracted records are exported to:

```text
forensic_timeline.csv
```

### Starting the Interactive Dashboard

```bash
python -m streamlit run dashboard.py
```

Once the dashboard opens in the browser, upload the generated CSV file to examine the reconstructed timeline.

## 8. Temporal Correlation Analysis

The dashboard allows the examiner to select an individual event and examine surrounding activities within a defined time window.

For example, a window of 30 minutes before and after a selected event can help identify potentially related activities across multiple evidence sources.

This functionality supports chronological reconstruction and the identification of patterns that may require further forensic examination.

## 9. Forensic Considerations

The tool is intended to operate on extracted working copies of digital evidence.

Original timestamps and evidence source references are retained in the primary extraction output where available. Normalised UTC timestamps are used to support chronological comparison.

The results should be cross-referenced with the original artefacts using established forensic tools.

Temporal proximity between events does not necessarily establish a causal relationship.

## 10. Limitations

- The tool does not perform physical disk acquisition.
- It does not recover deleted files or examine unallocated disk space.
- It supports selected Google Takeout artefact structures.
- Timestamp accuracy depends on the information recorded within the source artefacts.
- Different Google services may record the same underlying activity.
- The tool has not undergone independent forensic validation.

## 11. Educational Purpose

This project was developed for academic and educational purposes as a supplementary digital forensic analysis tool.

No original investigation evidence or personal data should be included in the public repository.

## 12. Artificial Intelligence Disclosure

This tool was developed with the assistance of OpenAI's ChatGPT, which supported code generation, debugging, technical implementation and documentation.

The purpose of using artificial intelligence was to develop a supplementary tool capable of extracting, organising and visualising historical timestamps from Google Takeout artefacts.

The tool was developed to support the forensic investigation rather than replace the examiner's analysis, interpretation or professional judgement.

AI-generated code should not be considered independently validated forensic software. Results produced by the tool should be verified against the original evidence using established forensic methods.

The use of artificial intelligence is disclosed here to maintain transparency, academic integrity and reproducibility.

## 13. AI Reproduction Prompt

The following prompt is provided as an illustrative reconstruction of the technical requirements used during development. It is not a verbatim transcript of the original AI conversations.

An examiner wishing to recreate a similar tool may use the following prompt:

> Develop a Python-based digital forensic timeline tool to assist with the examination of logically acquired Google Takeout artefacts.
>
> The programme should:
>
> - Accept an evidence directory as a command-line argument.
> - Recursively examine supported HTML, JSON and MBOX files.
> - Extract historical timestamps and associated activity descriptions.
> - Preserve original timestamps and evidence source references.
> - Normalise timestamps to Coordinated Universal Time (UTC).
> - Identify timestamps that cannot be reliably converted.
> - Organise extracted events chronologically.
> - Export the results to a CSV file.
> - Avoid modifying the original evidence files.
> - Provide an interactive dashboard using Streamlit and Plotly.
> - Allow filtering by date, keyword, activity category and evidence source.
> - Allow the examiner to select an event and examine surrounding activities within a configurable time window.
> - Allow selected events to be exported for further examination.
> - Include error handling, clear documentation and installation instructions.
> - Document technical and forensic limitations.
> - Use synthetic data for testing rather than confidential investigation evidence.
>
> The tool must support the examiner's investigation without automatically drawing conclusions about criminal activity, user intent or causation.

This prompt is provided for educational transparency and reproducibility. AI-generated implementations may differ and should be independently reviewed and tested before use.

## 14. Academic Integrity

This repository openly acknowledges the use of generative artificial intelligence during software development.

The software is presented as an AI-assisted supplementary forensic tool and is not claimed to be entirely independently programmed by the author.

The examiner remains responsible for verifying the extracted information, interpreting the evidence and ensuring that conclusions are supported by the available digital artefacts.

The use of this tool remains subject to the university's academic integrity regulations and the assessment-specific requirements.

## 15. Author

**Taison Filipe**

BSc (Hons) Cyber Security  
Leeds Beckett University

Fundamentals of Digital Forensics — 2026

**Declaration of AI Use**

Generative artificial intelligence (OpenAI ChatGPT) was used to assist in the development of a supplementary Python-based forensic timeline tool, including code generation, debugging and documentation. This assistance is disclosed in the accompanying GitHub repository. The examiner remains responsible for verifying the tool's outputs, interpreting the digital evidence and establishing the findings of the investigation.
