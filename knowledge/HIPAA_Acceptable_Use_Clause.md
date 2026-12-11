# Clause X — Acceptable Use of PHI, ePHI and Information Systems

**Applies to:** Infinitesol, Inc. as a HIPAA Business Associate | **Authority:** 45 CFR Parts 160 and 164 (Subparts C and E as applicable to Business Associates); Business Associate Agreements (BAAs); Ohio Revised Code (ORC) | **Control framework:** CIS Critical Security Controls v8.1 (safeguard references shown as [CIS x.y])

**X.1 Purpose and Applicability.** This clause sets the minimum acceptable-use rules for all workforce members, contractors, and subcontractors ("Users") who create, receive, maintain, or transmit Protected Health Information (PHI) or electronic PHI (ePHI) on behalf of Infinitesol's covered-entity clients, and for every Infinitesol-managed or approved system, device, account, or cloud service that can store, process, or access PHI. Where a BAA imposes a stricter requirement than this clause, the BAA governs. [CIS 3.1, 15.2, 15.4]

**X.2 Permitted Use and Minimum Necessary.** Users shall access, use, and disclose PHI only (a) as permitted by the applicable BAA, (b) as required to perform assigned job duties, and (c) limited to the minimum necessary to accomplish the intended purpose (45 CFR 164.502(b), 164.504(e)). Access is granted through a documented, role-based process and removed promptly on role change or termination. Accessing PHI out of curiosity, for personal reasons, or concerning oneself, family members, co-workers, or public figures without a documented business need is prohibited. [CIS 3.3, 3.7, 6.1, 6.2, 6.8]

**X.3 Account and Credential Use.** Each User shall use only their unique, individually assigned credentials (164.312(a)(2)(i)) managed through the central identity provider and protected by multi-factor authentication (164.312(d)). Users shall not share, lend, or disclose credentials, use another person's session, or bypass authentication, automatic logoff, logging, or other security controls (164.312(a)(2)(iii), 164.312(b)). Enterprise devices shall lock automatically after no more than 15 minutes of inactivity (2 minutes on mobile devices). [CIS 4.3, 4.10, 5.2, 5.3, 5.6, 6.3, 6.4, 6.5, 6.7]

**X.4 AWS Environment (us-east-2) Administrative Use.**
- a. Access to AWS accounts containing ePHI shall be made only through the Infinitesol identity provider and AWS IAM Identity Center using approved, role-based permission sets and dedicated administrative identities separate from day-to-day accounts. Use of the AWS root user is prohibited except for documented break-glass events approved by the Security Officer. [CIS 5.4, 6.5, 6.7, 6.8]
- b. Long-lived IAM access keys for human users are prohibited. Administrative and console/CLI access is permitted only from Infinitesol-managed, encrypted, EDR-protected administrative workstations (164.310(b)-(c)). Instance access shall use AWS Systems Manager Session Manager; opening inbound SSH/RDP to ePHI workloads is prohibited. [CIS 4.1, 4.4, 4.6, 12.8]
- c. ePHI may be stored or processed only in AWS HIPAA Eligible Services covered by the AWS BAA, and only in us-east-2 or the approved disaster-recovery region. [CIS 3.2, 3.8, 3.12, 15.4]
- d. Users shall not download, export, or copy ePHI from AWS to endpoints, personal storage, or non-production accounts. Non-production environments shall be separated from production and use de-identified (164.514(b)) or synthetic data only. [CIS 3.12, 3.13, 3.14, 16.8]
- e. Users shall not disable, alter, or evade CloudTrail, GuardDuty, Security Hub, AWS Config, KMS encryption, or Service Control Policies. [CIS 3.11, 8.1, 8.2, 8.9]

**X.5 Remote Work and Personal Devices (BYOD).**
- a. PHI may be accessed remotely only from Infinitesol-issued devices or personal devices enrolled in Infinitesol Mobile Device Management (MDM) that enforce full-disk encryption, screen lock, current OS patching, remote-wipe capability, and (on mobile) a separated enterprise workspace (164.310(c), 164.312(a)(2)(iv)). [CIS 1.1, 3.6, 4.1, 4.11, 4.12, 7.3]
- b. Remote access shall use the Infinitesol-approved VPN or zero-trust access service with MFA. Use of public or unsecured networks without that service is prohibited. [CIS 3.10, 6.4, 12.7]
- c. Users shall work in a location where screens and conversations cannot be seen or overheard by unauthorized persons, shall lock devices when unattended, and shall not allow family members or others to use devices that access PHI. [CIS 4.3, 14.4, 14.5, 14.8]
- d. Printing PHI at home or saving PHI to personal cloud storage, local folders on unmanaged devices, or unapproved applications is prohibited. [CIS 2.3, 3.13, 9.3]

**X.6 Generative AI and Automated Tools.**
- a. Users shall not enter, upload, or paste PHI into any artificial-intelligence tool, plug-in, browser extension, or service (including public chatbots and coding assistants) unless the tool is listed on the Infinitesol Approved AI Tools Register. [CIS 2.3, 2.5, 3.13, 9.3, 9.4]
- b. A tool may be approved for PHI only if (i) a subcontractor BAA is executed with the vendor (164.502(e)(1)(ii), 164.308(b)(1)), (ii) the vendor contractually does not use PHI to train models and limits retention, (iii) the tool is accessed through enterprise, logged accounts, and (iv) a risk assessment has been completed and recorded in the AI Inventory. [CIS 6.7, 15.1, 15.3, 15.4, 15.5]
- c. AI-generated output that relies on or contains PHI shall be reviewed by an accountable human before use or disclosure and is subject to the same handling rules as the source PHI. [CIS 3.1, 14.4]

**X.7 Email, Messaging and Removable Media.**
- a. PHI sent outside Infinitesol or client-approved domains shall be transmitted only through an approved encrypted mechanism (164.312(e)(1)). Auto-forwarding of business email to personal or external accounts is prohibited. [CIS 3.10, 3.13]
- b. PHI may be shared only through approved collaboration and messaging platforms covered by a BAA. Use of SMS/text messaging, personal email, or consumer messaging applications for PHI is prohibited. [CIS 2.5, 3.13, 15.4]
- c. Use of USB drives, external disks, and other removable media for PHI is prohibited unless the media is Infinitesol-issued, encrypted, approved in writing by the Security Officer, and tracked under the Device and Media Controls Standard (164.310(d)(1)). Autorun is disabled and removable media is scanned automatically on connection. [CIS 3.5, 3.9, 10.3, 10.4]

**X.8 Prohibited Activities.** Users shall not: (a) install unauthorized software or disable anti-malware protections (164.308(a)(5)(ii)(B)) [CIS 2.3, 2.5, 10.1, 10.2]; (b) attempt to access systems, data, or accounts beyond their authorization [CIS 6.8, 8.11]; (c) transfer PHI to any party not authorized by the BAA [CIS 3.13, 3.14]; (d) photograph or screen-capture PHI except as an approved business process [CIS 4.12, 14.4]; (e) use Infinitesol systems for unlawful, harassing, or non-business activity that creates security risk [CIS 9.2, 9.3]; or (f) remove, destroy, or re-identify PHI except as authorized [CIS 3.4, 3.5, 11.3].

**X.9 Ohio State-Law Requirements.**
- a. Unauthorized access to any Infinitesol or client computer system or network may constitute a criminal offense under ORC 2913.04(B). Login banners on administrative and application access points shall state that access is restricted to authorized users and that activity is monitored. Suspected unauthorized access may be referred to law enforcement under the Incident Response Plan. [CIS 4.1, 17.4]
- b. Mental-health records (ORC 5122.31) and HIV test results or diagnoses (ORC 3701.243) shall be accessed only by Users whose role specifically requires them, through the restricted-access controls and consent workflows defined by the client, and shall not be redisclosed without the required authorization and redisclosure notice. [CIS 3.3, 3.7, 3.12, 3.14, 6.8]

**X.10 Monitoring and No Expectation of Privacy.** Infinitesol monitors and logs use of its systems, cloud environments, email, endpoints, and approved AI tools to protect PHI and meet its obligations (164.308(a)(1)(ii)(D), 164.308(a)(5)(ii)(C)). Audit logs are centralized, reviewed on a defined schedule, and retained for no less than 90 days online and as otherwise required by contract or law. Users have no expectation of privacy in activity conducted on Infinitesol systems or accounts, subject to applicable law. [CIS 3.14, 8.1, 8.2, 8.5, 8.9, 8.10, 8.11, 13.1]

**X.11 Reporting.** Users shall report any actual or suspected violation of this clause, lost or stolen device, misdirected PHI, or security incident to the Security Officer immediately and in no case later than **24 hours** after discovery (164.308(a)(6)), using the published reporting channel. Infinitesol will notify affected covered-entity clients within the timeframe stated in each BAA and no later than required by 45 CFR 164.410. [CIS 14.6, 17.1, 17.2, 17.3, 17.4]

**X.12 Acknowledgment, Training and Evidence.** All Users shall sign an acceptable-use acknowledgment before receiving PHI access and annually thereafter, and shall complete HIPAA security awareness and role-specific training (164.308(a)(5)). The Compliance function shall retain signed acknowledgments, training records, MDM compliance reports, AI Tools Register approvals, removable-media approvals, and exception records for at least six (6) years (164.316(b)(2)(i)). [CIS 3.4, 14.1, 14.2, 14.3, 14.4, 14.6, 14.9]

**X.13 Exceptions and Sanctions.** Exceptions require a documented business justification, compensating controls, Security Officer approval, and an expiry date not exceeding twelve (12) months, recorded in the Exception Register. Violations are subject to sanctions under the Workforce Sanctions Policy (164.308(a)(1)(ii)(C)), up to and including termination of employment or contract, and may be reported to clients, regulators, or law enforcement as required. [No direct CIS safeguard — supports the annual documented-process reviews required in CIS 3.1, 4.1 and 14.1]

---
**Revision History**
| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-10-13 | Initial HIPAA Business Associate acceptable use clause with Ohio overlay |
| 1.1 | 2026-10-13 | Added CIS Controls v8.1 safeguard mapping; added session-lock timing, admin workstation separation, non-production separation, removable-media autorun/scan, and audit-log retention |
