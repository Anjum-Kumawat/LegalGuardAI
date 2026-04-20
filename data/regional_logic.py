# data/regional_logic.py — GDPR/CCPA/UK GDPR/PIPEDA/LGPD/DPDPA mapping

REGIONAL_LOGIC = {
    "Third-Party Sharing": {
        "EU":     {"status":"red",    "regulation":"GDPR Article 6 & 28",        "explanation":"Sharing personal data without explicit consent violates GDPR lawful basis."},
        "USA":    {"status":"yellow", "regulation":"CCPA S 1798.120",            "explanation":"CCPA grants California residents the right to opt out of sale of personal info."},
        "UK":     {"status":"red",    "regulation":"UK GDPR Article 6",          "explanation":"UK GDPR requires a lawful basis for sharing personal data with third parties."},
        "Canada": {"status":"red",    "regulation":"PIPEDA Principle 3",         "explanation":"PIPEDA requires consent for disclosure of personal information to third parties."},
        "Brazil": {"status":"red",    "regulation":"LGPD Article 7",             "explanation":"LGPD requires specific legal basis for data sharing, with free and informed consent."},
        "India":  {"status":"red",    "regulation":"DPDPA Section 6",            "explanation":"DPDPA requires explicit consent for sharing digital personal data."},
    },
    "Data Collection": {
        "EU":     {"status":"yellow", "regulation":"GDPR Article 5 (Minimisation)", "explanation":"Only data strictly necessary for the stated purpose should be collected."},
        "USA":    {"status":"yellow", "regulation":"CCPA S 1798.100",               "explanation":"Consumers have the right to know what personal data is collected."},
        "UK":     {"status":"yellow", "regulation":"UK GDPR Article 5",             "explanation":"Data must be adequate, relevant and limited to what is necessary."},
        "Canada": {"status":"yellow", "regulation":"PIPEDA Principle 4",            "explanation":"Collection must be limited to what is necessary for identified purposes."},
        "Brazil": {"status":"yellow", "regulation":"LGPD Article 6",                "explanation":"LGPD requires purpose limitation and data minimization."},
        "India":  {"status":"yellow", "regulation":"DPDPA Section 5",               "explanation":"Data fiduciary must notify purpose of data processing."},
    },
    "Data Retention": {
        "EU":     {"status":"red",    "regulation":"GDPR Article 5(1)(e)",       "explanation":"Data must not be kept longer than necessary."},
        "USA":    {"status":"green",  "regulation":"No federal mandate",         "explanation":"No federal retention limits exist in the USA."},
        "UK":     {"status":"red",    "regulation":"UK GDPR Article 5(1)(e)",    "explanation":"Storage limitation principle bans indefinite retention."},
        "Canada": {"status":"red",    "regulation":"PIPEDA Principle 5",         "explanation":"Data should only be retained as long as necessary for the purpose."},
        "Brazil": {"status":"red",    "regulation":"LGPD Article 16",            "explanation":"Data must be deleted when the purpose is fulfilled."},
        "India":  {"status":"red",    "regulation":"DPDPA Section 8(7)",         "explanation":"Data must be erased once purpose is achieved or consent withdrawn."},
    },
    "User Rights": {
        "EU":     {"status":"green",  "regulation":"GDPR Articles 15-22",        "explanation":"Access, erasure and portability rights align with GDPR."},
        "USA":    {"status":"green",  "regulation":"CCPA S 1798.100-1798.125",   "explanation":"Aligned with CCPA rights to access, delete and opt out."},
        "UK":     {"status":"green",  "regulation":"UK GDPR Articles 15-22",     "explanation":"UK GDPR mirrors EU GDPR in granting access, erasure, portability rights."},
        "Canada": {"status":"green",  "regulation":"PIPEDA Principle 9",         "explanation":"Individuals have a right to access their personal information."},
        "Brazil": {"status":"green",  "regulation":"LGPD Article 18",            "explanation":"Data subjects have rights of access, correction, deletion, portability."},
        "India":  {"status":"green",  "regulation":"DPDPA Section 11-13",        "explanation":"Data principals have rights to access, correction and erasure."},
    },
    "Arbitration": {
        "EU":     {"status":"red",    "regulation":"EU Unfair Contract Terms Directive", "explanation":"Mandatory arbitration waiving judicial rights is unenforceable in EU."},
        "USA":    {"status":"yellow", "regulation":"Federal Arbitration Act",            "explanation":"Arbitration is enforceable in USA but class waivers face scrutiny."},
        "UK":     {"status":"red",    "regulation":"UK Consumer Rights Act 2015",        "explanation":"UK law protects consumers from mandatory arbitration clauses."},
        "Canada": {"status":"yellow", "regulation":"Varies by province",                 "explanation":"Quebec bans forced arbitration for consumers; other provinces allow it."},
        "Brazil": {"status":"red",    "regulation":"Consumer Defense Code Art. 51",      "explanation":"Mandatory arbitration clauses in consumer contracts are generally void."},
        "India":  {"status":"yellow", "regulation":"Arbitration and Conciliation Act",   "explanation":"Arbitration is allowed but consumer disputes have parallel consumer forum access."},
    },
    "Liability": {
        "EU":     {"status":"yellow", "regulation":"EU Consumer Rights Directive", "explanation":"Broad liability exclusions may be unenforceable against EU consumers."},
        "USA":    {"status":"green",  "regulation":"Varies by state",              "explanation":"Liability disclaimers are broadly enforceable in the USA."},
        "UK":     {"status":"yellow", "regulation":"UK Consumer Rights Act 2015",  "explanation":"Liability exclusions against consumers have tight limits in the UK."},
        "Canada": {"status":"yellow", "regulation":"Consumer protection laws",     "explanation":"Provincial consumer laws limit broad liability exclusions."},
        "Brazil": {"status":"red",    "regulation":"Consumer Defense Code Art. 51","explanation":"Clauses excluding liability for consumer harm are null and void."},
        "India":  {"status":"yellow", "regulation":"Consumer Protection Act 2019", "explanation":"Liability exclusions face scrutiny under consumer protection law."},
    },
    "Other": {
        "EU":     {"status":"yellow","regulation":"General GDPR",   "explanation":"Requires manual review."},
        "USA":    {"status":"yellow","regulation":"General CCPA",   "explanation":"Requires manual review."},
        "UK":     {"status":"yellow","regulation":"General UK GDPR","explanation":"Requires manual review."},
        "Canada": {"status":"yellow","regulation":"General PIPEDA", "explanation":"Requires manual review."},
        "Brazil": {"status":"yellow","regulation":"General LGPD",   "explanation":"Requires manual review."},
        "India":  {"status":"yellow","regulation":"General DPDPA",  "explanation":"Requires manual review."},
    },
}

# Human-friendly region names with flags
REGION_NAMES = {
    "EU":     "🇪🇺 European Union (GDPR)",
    "USA":    "🇺🇸 United States (CCPA)",
    "UK":     "🇬🇧 United Kingdom (UK GDPR)",
    "Canada": "🇨🇦 Canada (PIPEDA)",
    "Brazil": "🇧🇷 Brazil (LGPD)",
    "India":  "🇮🇳 India (DPDPA)",
}


def get_regional_flag(category: str, region: str) -> dict:
    entry = REGIONAL_LOGIC.get(category, REGIONAL_LOGIC["Other"])
    # Fall back to EU if region not found (defensive)
    return entry.get(region, entry.get("EU", {
        "status": "yellow",
        "regulation": "Unknown",
        "explanation": "No mapping found.",
    }))


def list_available_regions() -> list:
    return list(REGION_NAMES.keys())
