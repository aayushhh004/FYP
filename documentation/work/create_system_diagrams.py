"""Generate source-derived WorkBloom documentation diagrams (no user data)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Ellipse, Circle, Polygon

OUT = Path(__file__).resolve().parents[1] / "assets"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "svg.fonttype": "none", "savefig.facecolor": "white"})
INK = "#153249"
ACCENT = "#177C85"
PALE = "#EFF7F7"
GRAY = "#647887"


def canvas(title, height=6.2, subtitle=None):
    fig, ax = plt.subplots(figsize=(5.7, height))
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    ax.set_xlim(0, 5.7)
    ax.set_ylim(0, height)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.text(2.85, height-.25, title, ha="center", va="center", fontsize=12,
            weight="bold", color=INK)
    if subtitle:
        ax.text(2.85, height-.57, subtitle, ha="center", va="center", fontsize=8.4, color=GRAY)
    return fig, ax


def box(ax, x, y, w, h, text, size=9, fill=PALE, rounded=True, weight="normal"):
    if rounded:
        patch = FancyBboxPatch((x-w/2, y-h/2), w, h,
                               boxstyle="round,pad=0.01,rounding_size=0.08",
                               edgecolor=ACCENT, facecolor=fill, linewidth=1.2, zorder=3)
    else:
        patch = Rectangle((x-w/2, y-h/2), w, h, edgecolor=INK,
                          facecolor=fill, linewidth=1.2, zorder=3)
    ax.add_patch(patch)
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=INK,
            linespacing=1.35, weight=weight, zorder=4)


def ellipse(ax, x, y, w, h, text, size=9):
    ax.add_patch(Ellipse((x, y), w, h, facecolor=PALE, edgecolor=ACCENT, lw=1.2, zorder=3))
    ax.text(x, y, text, ha="center", va="center", fontsize=size, color=INK, zorder=4)


def arrow(ax, points, label=None, label_xy=None, dashed=False, size=8.2, color=INK, head=True):
    if len(points)>2:
        xs, ys = zip(*points[:-1])
        ax.plot(xs, ys, color=color, lw=1.05, ls="--" if dashed else "-", zorder=1)
    patch = FancyArrowPatch(points[-2], points[-1], arrowstyle="-|>" if head else "-",
                            mutation_scale=9, lw=1.05, color=color,
                            linestyle="--" if dashed else "-", zorder=2)
    ax.add_patch(patch)
    if label:
        xy = label_xy or ((points[0][0]+points[-1][0])/2, (points[0][1]+points[-1][1])/2)
        ax.text(*xy, label, fontsize=size, color=INK, ha="center", va="center",
                bbox={"facecolor":"white", "edgecolor":"none", "pad":1.7}, zorder=5)


def store(ax, x, y, w, h, text, size=8.8):
    ax.add_patch(Rectangle((x-w/2, y-h/2), w, h, facecolor="white", edgecolor=INK, lw=1.1, zorder=3))
    ax.plot([x-w/2+.12, x-w/2+.12], [y-h/2, y+h/2], color=INK, lw=1.1, zorder=4)
    ax.text(x+.03, y, text, ha="center", va="center", fontsize=size, color=INK, zorder=4)


def footer(ax, text, y=.22):
    ax.text(2.85, y, text, ha="center", va="center", fontsize=8, color=GRAY, linespacing=1.35)


def save(fig, name):
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=240)
    plt.close(fig)


def architecture():
    fig, ax = canvas("Implemented system architecture", 6.8)
    box(ax, 2.85, 5.95, 4.7, .75,
        "Browser: React + Vite\nAccount screens • Assessment • Results • History", 10)
    arrow(ax, [(2.65,5.57),(2.65,4.94)], "JSON + session cookie", (1.8,5.26))
    arrow(ax, [(3.05,4.94),(3.05,5.57)], "JSON response", (4.05,5.26))
    box(ax, 2.85, 4.45, 4.7, .98,
        "FastAPI service: api.py\nSession verification • Input validation\nAssessment / account / history endpoints", 10)
    box(ax, 1.5, 2.94, 2.25, .88,
        "Prediction + advice\npredict.py\nrecommendations.py", 9.5)
    box(ax, 4.2, 2.94, 2.25, .88,
        "Persistence + security\ndatabase.py\nsecurity.py", 9.5)
    arrow(ax, [(1.5,3.96),(1.5,3.39)], "Validated inputs", (1.5,3.66))
    arrow(ax, [(4.2,3.96),(4.2,3.39)], "Queries / transactions", (4.2,3.66))
    store(ax, 1.5, 1.5, 2.25, .85, "Versioned model bundle\nactive_model.json\nmodel.joblib", 9)
    store(ax, 4.2, 1.5, 2.25, .85, "SQLite database\nusers • sessions\nassessments + legacy", 9)
    arrow(ax, [(1.5,2.48),(1.5,1.94)], "Load saved pipeline", (1.5,2.2))
    arrow(ax, [(4.2,2.48),(4.2,1.94)], "Read / write", (4.2,2.2))
    footer(ax, "Training is an offline process; submitting an assessment runs inference.\nThe deployed project configuration is local HTTP with SQLite.", .43)
    save(fig,"architecture")


def use_case():
    fig, ax = canvas("Active application: use-case diagram", 6.4)
    ax.add_patch(Rectangle((1.48,.68), 3.96,5.0,fill=False,edgecolor=GRAY,lw=1))
    ax.text(3.46,5.48,"WorkBloom",ha="center",fontsize=10,color=INK,weight="bold")
    ax.add_patch(Circle((.62,3.48),.15,fill=False,edgecolor=INK,lw=1.3))
    ax.plot([.62,.62],[3.33,2.82],color=INK,lw=1.3)
    ax.plot([.30,.94],[3.15,3.15],color=INK,lw=1.3)
    ax.plot([.62,.35],[2.82,2.5],color=INK,lw=1.3)
    ax.plot([.62,.89],[2.82,2.5],color=INK,lw=1.3)
    ax.text(.62,2.25,"User",ha="center",fontsize=10,color=INK)
    items=[(4.93,"Create an account"),(4.13,"Sign in / sign out"),
           (3.33,"Submit six-field assessment"),(2.53,"View score and advice"),
           (1.73,"Open previous results"),( .98,"Delete owned result")]
    for y,label in items:
        ellipse(ax,3.46,y,3.2,.58,label,9.3)
        arrow(ax,[(.95,3.15),(1.84,y)],head=False)
    footer(ax,"Assessment and saved-result operations require a signed-in account.",.28)
    save(fig,"use_case")


def dfd0():
    fig, ax = canvas("Assessment subsystem: DFD level 0", 4.9,
                     "Context boundary for the prediction-and-save operation")
    box(ax,2.85,3.58,2.25,.7,"User / browser",10,fill="white",rounded=False)
    box(ax,2.85,1.65,3.05,1.05,"0. Create assessment\nWorkBloom",11)
    arrow(ax,[(2.35,3.22),(2.35,2.19)],"Six inputs +\nsession cookie",(1.52,2.71),size=9)
    arrow(ax,[(3.36,2.19),(3.36,3.22)],"Saved assessment\nor validation / service error",(4.2,2.71),size=8.6)
    footer(ax,"Account, history and deletion use cases are outside this DFD's scope.",.35)
    save(fig,"dfd_level0")


def dfd1():
    fig, ax = canvas("Assessment subsystem: DFD level 1", 7.6,
                     "Decomposition of process 0; external inputs and outputs preserved")
    box(ax,2.85,6.45,2.1,.6,"User / browser",10,fill="white",rounded=False)
    box(ax,1.85,5.12,2.2,.78,"1.1 Validate session\nand six inputs",9.6)
    store(ax,4.42,5.12,1.86,.78,"D1 Users\nD2 Sessions",9.2)
    arrow(ax,[(2.32,6.14),(2.32,5.52)],"Inputs + cookie",(1.65,5.86))
    arrow(ax,[(2.96,5.25),(3.48,5.25)],"Lookup",(3.22,5.44),size=7.8)
    arrow(ax,[(3.48,4.98),(2.96,4.98)],"Identity",(3.22,4.78),size=7.8)
    box(ax,1.85,3.60,2.2,.88,"1.2 Calculate score\nand recommendations",9.6)
    store(ax,4.42,3.60,1.86,.78,"D3 Active model\nbundle",9.2)
    arrow(ax,[(1.85,4.72),(1.85,4.05)],"Validated six inputs",(1.85,4.4))
    arrow(ax,[(3.48,3.6),(2.96,3.6)],"Pipeline +\nmetadata",(3.2,3.99),size=7.8)
    box(ax,1.85,2.0,2.2,.88,"1.3 Persist and\nserialize assessment",9.6)
    store(ax,4.42,2.0,1.86,.78,"D4 Assessments",9.2)
    arrow(ax,[(1.85,3.15),(1.85,2.45)],"Score + model identity\n+ advice + input snapshot",(1.85,2.81),size=8)
    arrow(ax,[(2.96,2.13),(3.48,2.13)],"Insert",(3.22,2.32),size=7.8)
    arrow(ax,[(3.48,1.87),(2.96,1.87)],"Saved row",(3.22,1.66),size=7.8)
    arrow(ax,[(1.05,1.55),(1.05,1.05),(.30,1.05),(.30,6.45),(1.78,6.45)])
    ax.text(.45,3.48,"Saved assessment / error",rotation=90,ha="left",va="center",color=INK,fontsize=8.4,
            bbox={"facecolor":"white","edgecolor":"none","pad":1})
    arrow(ax,[(.74,5.12),(.30,5.12)],dashed=True)
    arrow(ax,[(.74,3.6),(.30,3.6)],dashed=True)
    footer(ax,"User identity accompanies the data through persistence.\nDashed branches denote validation or model errors; failed predictions are not saved.",.44)
    save(fig,"dfd_level1")


def dfd2():
    fig, ax = canvas("Assessment subsystem: DFD level 2", 7.2,
                     "Decomposition of process 1.2: score and recommendation calculation")
    box(ax,2.1,6.03,2.78,.58,"From 1.1: validated six inputs",9,fill="white",rounded=False)
    steps=[(4.95,"1.2.1 Normalize categories\nand build feature row"),
           (3.58,"1.2.2 Run saved pipeline\nand reject non-finite output"),
           (2.17,"1.2.3 Apply deterministic\nrecommendation bands")]
    for y,txt in steps:
        box(ax,2.1,y,2.78,.8,txt,9.5)
    arrow(ax,[(2.1,5.73),(2.1,5.36)])
    arrow(ax,[(2.1,4.54),(2.1,3.99)],"Feature row",(2.1,4.26))
    arrow(ax,[(2.1,3.17),(2.1,2.58)],"Raw score + model identity",(2.1,2.87),size=8.4)
    store(ax,4.66,3.58,1.50,.96,"D3 Active\nmodel bundle",9)
    arrow(ax,[(3.9,3.58),(3.5,3.58)],"Pipeline + metadata",(4.47,4.2),size=8)
    box(ax,2.1,.93,2.78,.64,"To 1.3: score, model,\nadvice and input snapshot",9,fill="white",rounded=False)
    arrow(ax,[(2.1,1.76),(2.1,1.26)])
    box(ax,4.66,1.98,1.50,.7,"To caller:\nservice error",8.9,fill="white",rounded=False)
    arrow(ax,[(3.0,3.17),(3.0,3.02),(4.66,3.02),(4.66,2.34)],dashed=True,
          label="Prediction error",label_xy=(4.6,2.73),size=8)
    footer(ax,"Advice bands: <0.30; 0.30–<0.60; 0.60–1.00; outside 0–1 flagged.\nThe model is loaded for inference; no request-time training takes place.",.26)
    save(fig,"dfd_level2")


def entity(ax,x,y,w,rows,head):
    rowh=.245
    h=.38+len(rows)*rowh+.12
    box(ax,x,y,w,h,"",rounded=False,fill="white")
    ax.add_patch(Rectangle((x-w/2,y+h/2-.38),w,.38,facecolor=PALE,edgecolor=INK,lw=.8,zorder=4))
    ax.text(x,y+h/2-.19,head,ha="center",va="center",fontsize=9.5,color=INK,weight="bold",zorder=5)
    for i,row in enumerate(rows):
        ax.text(x-w/2+.12,y+h/2-.54-i*rowh,row,ha="left",va="center",fontsize=8.3,color=INK,zorder=5)
    return h


def active_erd():
    fig,ax=canvas("Active storage: entity–relationship diagram",7.7,
                  "Cardinality notation: 1 = one; 0..* = zero or many")
    uh=entity(ax,2.85,5.75,2.9,["id  PK","name","email  UNIQUE, NOCASE","password_hash","created_at"],"users")
    sh=entity(ax,1.38,3.55,2.35,["token_hash  PK","user_id  FK → users.id","expires_at"],"sessions")
    ah=entity(ax,4.12,2.88,2.62,["id  PK","user_id  FK → users.id","inputs_json","prediction","model_name","model_version","recommendations_json","created_at"],"assessments")
    arrow(ax,[(2.1,5.75-uh/2),(2.1,4.62),(1.38,4.62),(1.38,3.55+sh/2)],head=False)
    arrow(ax,[(3.6,5.75-uh/2),(3.6,4.62),(4.12,4.62),(4.12,2.88+ah/2)],head=False)
    ax.text(1.95,4.92,"1",fontsize=9,color=INK)
    ax.text(1.49,4.33,"0..*",fontsize=9,color=INK)
    ax.text(3.69,4.92,"1",fontsize=9,color=INK)
    ax.text(4.25,4.27,"0..*",fontsize=9,color=INK)
    entity(ax,1.38,1.45,2.35,["key  PK","count","reset_at"],"login_attempts")
    ax.text(1.38,.56,"Independent rate-limit store",ha="center",fontsize=8,color=GRAY)
    footer(ax,"Each assessment snapshots six inputs and exact advice as JSON text.\nForeign-key deletes cascade. Other retained tables are shown separately.",.27)
    save(fig,"erd_active")


def legacy_erd():
    fig,ax=canvas("Retained legacy schema relationships",6.3,
                  "Compatibility endpoints exist; these features are absent from the active UI")
    entity(ax,2.85,5.05,2.0,["id  PK"],"users")
    entity(ax,1.03,3.33,1.77,["user_id  PK / FK","four profile inputs"],"profiles")
    entity(ax,2.85,3.25,1.65,["id  PK","user_id  FK","week","UNIQUE(user, week)"],"entries")
    entity(ax,4.68,3.33,1.76,["token_hash  PK","user_id  FK","expires_at"],"manager_invites")
    entity(ax,2.85,1.23,2.5,["id  PK","entry_id  FK","prediction / inputs / model"],"prediction_history")
    arrow(ax,[(2.15,4.68),(2.15,4.35),(1.03,4.35),(1.03,3.82)],head=False)
    arrow(ax,[(2.85,4.67),(2.85,3.99)],head=False)
    arrow(ax,[(3.55,4.68),(3.55,4.35),(4.68,4.35),(4.68,3.95)],head=False)
    arrow(ax,[(2.85,2.50),(2.85,1.85)],head=False)
    for x,y,t in [(2.28,4.46,"1"),(.84,4.07,"0..1"),(2.98,4.49,"1"),(2.98,4.02,"0..*"),
                  (3.32,4.46,"1"),(4.83,4.06,"0..*"),(2.97,2.36,"1"),(2.97,1.97,"0..*")]:
        ax.text(x,y,t,fontsize=8.8,color=INK)
    footer(ax,"Physical invite relationship is one-to-many; API replaces a user's prior invite.\nUsers also relate to active assessments and sessions in the companion diagram.",.30)
    save(fig,"erd_legacy")


def modules():
    fig,ax=canvas("Conceptual module and class view",6.9,
                  "Components and dependencies; the application is not implemented as all classes")
    box(ax,2.85,5.78,4.85,.75,"«React components»\nApp → Auth / Assessment / Results / History",10)
    box(ax,2.85,4.23,4.85,1.1,
        "«Python module» api.py\nRoutes, current_user(), create_assessment()\n«Pydantic classes» Login, Register, AssessmentInput",9.6)
    arrow(ax,[(2.85,5.4),(2.85,4.8)],"HTTP JSON requests",(2.85,5.1))
    box(ax,1.43,2.52,2.18,1.10,"«modules»\npredict.py\nrecommendations.py\nmodel_pipeline.py",9.6)
    box(ax,4.27,2.52,2.18,1.10,"«modules»\ndatabase.py\nsecurity.py",9.6)
    arrow(ax,[(1.43,3.66),(1.43,3.09)],"calls",(1.43,3.39))
    arrow(ax,[(4.27,3.66),(4.27,3.09)],"calls",(4.27,3.39))
    box(ax,1.43,1.04,2.18,.72,"«saved object»\nscikit-learn Pipeline",9.4,fill="white")
    store(ax,4.27,1.04,2.18,.72,"SQLite\nsqlite_schema.sql",9.4)
    arrow(ax,[(1.43,1.96),(1.43,1.41)],"loads / predicts",(1.43,1.69))
    arrow(ax,[(4.27,1.96),(4.27,1.41)],"SQL transactions",(4.27,1.69))
    footer(ax,"Arrows denote dependencies or calls, not inheritance.",.28)
    save(fig,"conceptual_modules")


def generalizes(ax, points):
    """UML generalization points from a subclass to its actual superclass."""
    if len(points)>2:
        xs,ys=zip(*points[:-1])
        ax.plot(xs,ys,color=INK,lw=1.05,zorder=1)
    ax.add_patch(FancyArrowPatch(points[-2],points[-1],arrowstyle="-|>",
                                mutation_scale=13,lw=1.05,edgecolor=INK,
                                facecolor="white",zorder=2))


def class_models():
    fig,ax=canvas("Implemented request-model class diagram",8.5,
                  "Pydantic classes in api.py; hollow triangles point to the superclass")
    bh=entity(ax,2.85,7.35,2.6,["«external Pydantic class»"],"BaseModel")
    ih=entity(ax,2.85,6.28,2.6,["Config: extra = 'forbid'"],"InputModel")
    generalizes(ax,[(2.85,6.28+ih/2),(2.85,7.35-bh/2)])
    lh=entity(ax,.98,4.65,1.68,["email: str","password: str"],"Login")
    ph=entity(ax,2.85,4.41,1.77,["gender: Literal","company_type: Literal","wfh_setup: Literal","designation: int"],"Profile")
    wh=entity(ax,4.72,4.65,1.75,["resource_allocation: int","mental_fatigue: float"],"WeeklyInputs")
    generalizes(ax,[(.98,4.65+lh/2),(.98,5.45),(2.6,5.45),(2.6,6.28-ih/2)])
    generalizes(ax,[(2.85,4.41+ph/2),(2.85,6.28-ih/2)])
    generalizes(ax,[(4.72,4.65+wh/2),(4.72,5.45),(3.1,5.45),(3.1,6.28-ih/2)])
    rh=entity(ax,.98,3.05,1.68,["name: str"],"Register")
    eh=entity(ax,4.72,3.05,1.75,["week: date","notes: str"],"EntryInput")
    generalizes(ax,[(.98,3.05+rh/2),(.98,4.65-lh/2)])
    generalizes(ax,[(4.72,3.05+eh/2),(4.72,4.65-wh/2)])
    ah=entity(ax,2.85,1.70,2.85,["Inherits all six input fields"],"AssessmentInput")
    generalizes(ax,[(2.85,1.70+ah/2),(2.85,4.41-ph/2)])
    generalizes(ax,[(3.48,1.70+ah/2),(3.77,2.18),(3.77,3.89),(4.72,3.89),(4.72,4.65-wh/2)])
    ax.text(2.85,2.43,"Multiple inheritance",ha="center",fontsize=8.1,color=GRAY,
            bbox={"facecolor":"white","edgecolor":"none","pad":1})
    footer(ax,"Literal domains: Female / Male; Product / Service; Yes / No.\nOnly fields declared in each class are listed; inherited fields are not repeated.\nEntryInput serves the retained weekly API. AssessmentInput serves the active form.",.54)
    save(fig,"class_models")


def sequence():
    fig,ax=canvas("Successful assessment: sequence diagram",7.25,
                  "Authenticated request; model and database errors follow separate response paths")
    xs=[.65,2.05,3.65,5.08]
    labels=["Browser","FastAPI","Predictor\n+ advice","SQLite"]
    for x,label in zip(xs,labels):
        box(ax,x,6.15,1.04,.58,label,8.5)
        ax.plot([x,x],[.8,5.84],ls="--",color=GRAY,lw=.8,zorder=0)
    events=[(5.50,0,1,"POST six inputs + cookie",False),
            (5.04,1,3,"Resolve session → user",False),
            (4.58,3,1,"Authenticated user",True),
            (3.77,1,2,"Validated model inputs",False),
            (2.85,2,1,"Score + model identity + advice",True),
            (2.34,1,3,"Insert assessment snapshot",False),
            (1.87,3,1,"Saved row (id + UTC time)",True),
            (1.27,1,0,"201: saved assessment",True)]
    for y,a,b,label,dashed in events:
        arrow(ax,[(xs[a],y),(xs[b],y)],label,((xs[a]+xs[b])/2,y+.17),dashed=dashed,size=8.1)
    box(ax,2.05,4.15,1.3,.35,"Validate body",8,fill="white")
    box(ax,3.65,3.29,1.35,.50,"Run pipeline\nApply score bands",8,fill="white")
    footer(ax,"Prediction completes before insertion. Only the authenticated user's id is saved.",.36)
    save(fig,"sequence_assessment")


def diamond(ax,x,y,w,h,text):
    ax.add_patch(Polygon([(x,y+h/2),(x+w/2,y),(x,y-h/2),(x-w/2,y)],
                         facecolor="white",edgecolor=ACCENT,lw=1.2,zorder=3))
    ax.text(x,y,text,ha="center",va="center",fontsize=8.5,color=INK,zorder=4)


def activity():
    fig,ax=canvas("Assessment activity flow",7.7)
    x=2.3
    ax.add_patch(Circle((x,6.96),.07,color=INK))
    box(ax,x,6.39,2.6,.55,"Enter six inputs and submit",9.5)
    diamond(ax,x,5.48,2.5,.78,"Session and\ninputs valid?")
    box(ax,x,4.40,2.6,.6,"Run saved model pipeline",9.5)
    diamond(ax,x,3.34,2.5,.78,"Prediction\nsucceeded?")
    box(ax,x,2.23,2.6,.66,"Generate advice and\nsave assessment snapshot",9.5)
    box(ax,x,1.18,2.6,.55,"Display score and advice",9.5)
    for y1,y2 in [(6.89,6.68),(6.1,5.88),(5.08,4.72),(4.09,3.74),(2.94,2.58),(1.88,1.47)]:
        arrow(ax,[(x,y1),(x,y2)])
    ax.text(x+.10,4.90,"Yes",fontsize=8,color=INK)
    ax.text(x+.10,2.78,"Yes",fontsize=8,color=INK)
    box(ax,4.8,5.48,1.2,.69,"Return 401\nor 422",8.7,fill="white")
    box(ax,4.8,3.34,1.2,.69,"Return 503\nNo result saved",8.4,fill="white")
    arrow(ax,[(3.57,5.48),(4.18,5.48)],"No",(3.89,5.69),size=8)
    arrow(ax,[(3.57,3.34),(4.18,3.34)],"No",(3.89,3.55),size=8)
    arrow(ax,[(x,.90),(x,.55)])
    ax.add_patch(Circle((x,.47),.10,fill=False,edgecolor=INK,lw=1.2))
    ax.add_patch(Circle((x,.47),.065,color=INK))
    ax.add_patch(Circle((4.8,4.78),.10,fill=False,edgecolor=INK,lw=1.2))
    ax.add_patch(Circle((4.8,4.78),.065,color=INK))
    arrow(ax,[(4.8,5.12),(4.8,4.89)])
    ax.add_patch(Circle((4.8,2.64),.10,fill=False,edgecolor=INK,lw=1.2))
    ax.add_patch(Circle((4.8,2.64),.065,color=INK))
    arrow(ax,[(4.8,2.98),(4.8,2.75)])
    footer(ax,"Every successful submission creates a separate saved assessment.",.18)
    save(fig,"activity_assessment")


if __name__ == "__main__":
    for fn in [architecture,use_case,dfd0,dfd1,dfd2,active_erd,legacy_erd,modules,class_models,sequence,activity]:
        fn()
    print(f"Generated 11 PNG and 11 SVG diagrams in {OUT}")
