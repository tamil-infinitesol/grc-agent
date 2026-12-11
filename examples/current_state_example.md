# Current state — example input for `grc-agent gap soc2 --state examples/current_state_example.md`

Replace this with a factual description of your environment. Do not include PHI, secrets or customer data.

- Identity: Okta SSO for most SaaS; MFA enforced for Okta. AWS console uses IAM Identity Center via Okta.
  Two legacy IAM users with access keys still exist for CI.
- Access reviews: none performed formally. Offboarding is a Jira ticket to IT; no SLA.
- Endpoints: Intune enrolled for corporate laptops (~90%); Defender for Endpoint deployed. BYOD phones not managed.
- Logging: CloudTrail enabled in the production account only; no SIEM; GuardDuty on in us-east-2.
- Change management: GitHub pull requests require one reviewer; no separation for infrastructure changes.
- Vendor management: no formal process; BAAs signed with AWS and Google Workspace.
- Policies: draft Acceptable Use Policy; no Information Security Policy approved by leadership.
- Incident response: informal; no plan or tabletop exercise.
- Backups: RDS automated backups (7 days); restore never tested.
- Training: none since 2025.
- AI: engineers use GitHub Copilot; product team piloting an LLM summarisation feature on customer tickets.
