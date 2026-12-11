# Knowledge base notices

Files in this folder are loaded by the agent and cited as `[K#]` in its answers. Add your own
`.md`, `.txt`, `.csv` or `.pdf` files (policies, SOPs, audit reports, control matrices) and they
are picked up automatically. Retrieval runs locally; only the top matching excerpts are sent to
Gemini with each request.

| File | Source | Notes |
|---|---|---|
| `CIS_Controls_Guide_v8.1.2.txt` | Center for Internet Security, *CIS Critical Security Controls v8.1* (March 2025) | Unmodified text of the CIS guide. See licence below. |
| `HIPAA_Acceptable_Use_Clause.md` | Internal (GRC Manager project) | HIPAA BA acceptable-use clause, Ohio overlay, CIS v8.1 mapping. |
| `HIPAA_AUP_Evidence_Matrix.csv` | Internal (GRC Manager project) | Evidence matrix for the AUP clause. |
| `HIPAA_Azure_to_AWS_Migration_Checklist.csv` | Internal (GRC Manager project) | 45 CFR + Ohio migration checklist (Final version). |

## CIS Controls licence

The CIS Critical Security Controls® are © Center for Internet Security, Inc. and licensed under the
[Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International Public License](https://creativecommons.org/licenses/by-nc-nd/4.0/legalcode).
They are included here unmodified, for non-commercial use, with credit to CIS. Always refer to
<https://www.cisecurity.org/controls/> for the most up-to-date guidance. Commercial use requires prior
approval from CIS. **Keep this repository private** (or remove the CIS file) if your use could be
considered commercial.

## Internal documents

The HIPAA documents describe internal controls. Keep this repository **private** unless you have
approved their publication.
