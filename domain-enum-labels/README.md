# domain-enum-labels

Arabic and English labels for the fixed values of the system. The frontend
(`localization/domainEnumLabels.ts`) and the email templates read them from here.

One key per enum, one entry per value. The keys match the enum values in the code.

**Not here: priority level names.** Each tenant defines its own levels with an
Arabic and an English name (ADR-016), so the names come from the `priority_levels`
rows through the API, not from this file.
