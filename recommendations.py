def recommendations_for(burn_rate):
    if not 0 <= burn_rate <= 1:
        return {"level": "Outside expected range", "items": [
            "Review the entered information before using this estimate."
        ]}
    if burn_rate < 0.3:
        return {"level": "Lower score", "items": [
            "Keep a manageable task list and regular breaks.",
            "Continue setting clear boundaries between work and personal time.",
        ]}
    if burn_rate < 0.6:
        return {"level": "Middle score", "items": [
            "Review this week's tasks and agree which ones matter most.",
            "Plan breaks between demanding tasks.",
            "Discuss deadlines or additional support with your manager if needed.",
        ]}
    return {"level": "Higher score", "items": [
        "Discuss your workload and available support with your manager.",
        "Consider postponing nonessential tasks or sharing responsibilities.",
        "Protect time away from work and review whether the workload improves.",
    ]}
