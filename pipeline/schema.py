"""Variables recorded for each simulated case.

This file is the single source of truth for names, units and valid ranges.
The simulator, the training scripts, the API validation and the web form
all read from it, so a change here propagates everywhere.
"""

CLASSES = [
    "Dengue",
    "Malaria",
    "Typhoid fever",
    "Tuberculosis",
    "COVID-19",
    "Hepatitis B",
    "Non-specific illness",
]

REFERENCE_CLASS = "Non-specific illness"

# kind: "num" continuous / count, "bin" 0 = absent, 1 = present,
#       "ord" 0-3 severity (none, mild, moderate, severe),
#       "test" -1 = not done, 0 = negative, 1 = positive
FEATURES = [
    # History
    dict(key="age", label="Age", group="History", kind="num", unit="years", min=1, max=90, step=1,
         desc="Age at presentation."),
    dict(key="sex_male", label="Male sex", group="History", kind="bin",
         desc="1 if recorded as male."),
    dict(key="days_ill", label="Days unwell", group="History", kind="num", unit="days", min=1, max=60, step=1,
         desc="Days since the first symptom."),
    dict(key="fever_days", label="Days of fever", group="History", kind="num", unit="days", min=0, max=60, step=1,
         desc="Days with a recorded or reported fever. Cannot exceed days unwell."),
    dict(key="travel_endemic", label="Recent travel to endemic area", group="History", kind="bin",
         desc="Travel to a malaria or dengue endemic area in the last 3 weeks."),
    dict(key="mosquito_bites", label="Frequent mosquito bites", group="History", kind="bin",
         desc="Reports frequent mosquito bites in the last 2 weeks."),
    dict(key="unsafe_water", label="Untreated water or street food", group="History", kind="bin",
         desc="Drank untreated water or ate uncooked street food in the last 3 weeks."),
    dict(key="sick_contact", label="Contact with a coughing person", group="History", kind="bin",
         desc="Close household or work contact with someone who has a persistent cough."),

    # Symptoms
    dict(key="headache", label="Headache", group="Symptoms", kind="ord", min=0, max=3, step=1,
         desc="Severity 0-3."),
    dict(key="myalgia", label="Muscle aches", group="Symptoms", kind="ord", min=0, max=3, step=1,
         desc="Severity 0-3."),
    dict(key="arthralgia", label="Joint pain", group="Symptoms", kind="ord", min=0, max=3, step=1,
         desc="Severity 0-3."),
    dict(key="retro_orbital_pain", label="Pain behind the eyes", group="Symptoms", kind="bin",
         desc="Pain on eye movement or behind the eyes."),
    dict(key="chills", label="Shaking chills", group="Symptoms", kind="bin",
         desc="Rigors or shaking chills."),
    dict(key="cough_days", label="Days of cough", group="Symptoms", kind="num", unit="days", min=0, max=60, step=1,
         desc="Duration of cough; 0 if no cough."),
    dict(key="breathless", label="Breathlessness", group="Symptoms", kind="ord", min=0, max=3, step=1,
         desc="Severity 0-3."),
    dict(key="anosmia", label="Loss of smell or taste", group="Symptoms", kind="bin",
         desc="New loss of smell or taste."),
    dict(key="abdominal_pain", label="Abdominal pain", group="Symptoms", kind="ord", min=0, max=3, step=1,
         desc="Severity 0-3."),
    dict(key="diarrhoea", label="Diarrhoea", group="Symptoms", kind="bin",
         desc="Three or more loose stools a day."),
    dict(key="vomiting", label="Vomiting", group="Symptoms", kind="bin",
         desc="Any vomiting during the illness."),
    dict(key="rash", label="Rash", group="Symptoms", kind="bin",
         desc="Any new rash."),
    dict(key="jaundice", label="Yellow eyes or skin", group="Symptoms", kind="bin",
         desc="Visible jaundice."),
    dict(key="night_sweats", label="Night sweats", group="Symptoms", kind="bin",
         desc="Drenching night sweats."),
    dict(key="weight_loss", label="Weight loss", group="Symptoms", kind="bin",
         desc="Unintended loss of more than 5% body weight."),

    # Examination
    dict(key="temp_c", label="Temperature", group="Examination", kind="num", unit="°C", min=35.0, max=42.0, step=0.1,
         desc="Highest temperature on the day of assessment."),
    dict(key="pulse", label="Pulse", group="Examination", kind="num", unit="/min", min=40, max=180, step=1,
         desc="Resting heart rate."),
    dict(key="resp_rate", label="Respiratory rate", group="Examination", kind="num", unit="/min", min=8, max=50, step=1,
         desc="Breaths per minute."),
    dict(key="spo2", label="Oxygen saturation", group="Examination", kind="num", unit="%", min=70, max=100, step=1,
         desc="Pulse oximetry on room air."),
    dict(key="systolic_bp", label="Systolic blood pressure", group="Examination", kind="num", unit="mmHg", min=60, max=200, step=1,
         desc="Seated systolic pressure."),

    # Blood tests
    dict(key="wbc", label="White cell count", group="Blood tests", kind="num", unit="×10⁹/L", min=0.5, max=40.0, step=0.1,
         desc="Total leucocyte count."),
    dict(key="lymph_pct", label="Lymphocytes", group="Blood tests", kind="num", unit="%", min=2, max=80, step=1,
         desc="Lymphocytes as a share of white cells."),
    dict(key="platelets", label="Platelets", group="Blood tests", kind="num", unit="×10⁹/L", min=5, max=800, step=1,
         desc="Platelet count."),
    dict(key="haemoglobin", label="Haemoglobin", group="Blood tests", kind="num", unit="g/dL", min=4.0, max=19.0, step=0.1,
         desc="Haemoglobin concentration."),
    dict(key="crp", label="CRP", group="Blood tests", kind="num", unit="mg/L", min=0, max=400, step=1,
         desc="C-reactive protein."),
    dict(key="alt", label="ALT", group="Blood tests", kind="num", unit="U/L", min=3, max=3000, step=1,
         desc="Alanine aminotransferase."),
    dict(key="bilirubin", label="Bilirubin", group="Blood tests", kind="num", unit="µmol/L", min=2, max=500, step=1,
         desc="Total bilirubin."),

    # Specific tests (Track B only)
    dict(key="t_ns1", label="Dengue NS1 antigen", group="Specific tests", kind="test", target="Dengue",
         desc="Rapid NS1 antigen test."),
    dict(key="t_malaria_rdt", label="Malaria rapid test", group="Specific tests", kind="test", target="Malaria",
         desc="Rapid diagnostic test for Plasmodium antigens."),
    dict(key="t_blood_culture", label="Blood culture (Salmonella Typhi)", group="Specific tests", kind="test", target="Typhoid fever",
         desc="Blood culture growing S. Typhi."),
    dict(key="t_tb_naat", label="Sputum TB NAAT", group="Specific tests", kind="test", target="Tuberculosis",
         desc="Nucleic acid amplification test on sputum."),
    dict(key="t_sars_pcr", label="SARS-CoV-2 PCR", group="Specific tests", kind="test", target="COVID-19",
         desc="Nasopharyngeal RT-PCR."),
    dict(key="t_hbsag", label="HBsAg", group="Specific tests", kind="test", target="Hepatitis B",
         desc="Hepatitis B surface antigen."),
    dict(key="t_anti_hbc_igm", label="Anti-HBc IgM", group="Specific tests", kind="test", target="Hepatitis B",
         desc="IgM antibody to hepatitis B core antigen."),
]

for f in FEATURES:
    if f["kind"] == "bin":
        f.update(min=0, max=1, step=1)
    if f["kind"] == "test":
        f.update(min=-1, max=1, step=1)
    f.setdefault("unit", "")

BY_KEY = {f["key"]: f for f in FEATURES}

CLINICAL = [f["key"] for f in FEATURES if f["kind"] != "test"]
TESTS = [f["key"] for f in FEATURES if f["kind"] == "test"]

TRACKS = {
    "A": {"name": "Clinical findings only", "features": CLINICAL},
    "B": {"name": "Clinical findings and specific tests", "features": CLINICAL + TESTS},
}

# Blood tests that the simulator leaves blank for some cases (test not sent).
SOMETIMES_MISSING = ["lymph_pct", "crp", "alt", "bilirubin"]

TARGET = "diagnosis"
