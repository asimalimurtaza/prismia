DEPARTMENT_RESOURCES = {
    "engineering": {
        "equipment": ["laptop", "monitor", "keyboard", "headset"],
        "access": ["github", "jira", "slack", "aws-console", "confluence"],
    },
    "hr": {
        "equipment": ["laptop", "monitor"],
        "access": ["bamboohr", "slack", "google-workspace", "confluence"],
    },
    "sales": {
        "equipment": ["laptop", "phone"],
        "access": ["salesforce", "slack", "google-workspace", "hubspot"],
    },
}

def get_resources_for_department(department: str) -> dict:
    key = department.strip().lower()
    return DEPARTMENT_RESOURCES.get(key, {
        "equipment": ["laptop"],
        "access": ["slack", "google-workspace"],
    })