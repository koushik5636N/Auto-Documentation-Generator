from flask import Flask, render_template, request, send_from_directory, redirect, url_for
import joblib
import os
from datetime import datetime
from jinja2 import Template

app = Flask(__name__)

BASE_DIR = os.path.dirname(__file__)
MODEL_DIR = os.path.join(BASE_DIR, 'models')
DOC_TEMPLATES_DIR = os.path.join(BASE_DIR, 'doc_templates')
GENERATED_DIR = os.path.join(BASE_DIR, 'generated_docs')

os.makedirs(DOC_TEMPLATES_DIR, exist_ok=True)
os.makedirs(GENERATED_DIR, exist_ok=True)

# ------------------ Load ML model for clarity checker ------------------

model_path = os.path.join(MODEL_DIR, 'req_clarity_model.joblib')
vec_path = os.path.join(MODEL_DIR, 'req_vectorizer.joblib')

clarity_model = None
vectorizer = None

if os.path.exists(model_path) and os.path.exists(vec_path):
    clarity_model = joblib.load(model_path)
    vectorizer = joblib.load(vec_path)
else:
    print('WARNING: Model files not found in models/. Clarity checker will not work until you add them.')


def score_requirement(text: str):
    """Return (label, probability) for a single requirement string."""
    if clarity_model is None or vectorizer is None:
        return 'Model not loaded', 0.0
    X = vectorizer.transform([text])
    prob_good = clarity_model.predict_proba(X)[0, 1]
    label = 'Good / Clear' if prob_good >= 0.5 else 'Vague / Weak'
    return label, round(float(prob_good), 3)


# ------------------ Helper for text document generation ------------------

def render_text_template(template_name, context, output_name):
    template_path = os.path.join(DOC_TEMPLATES_DIR, template_name)
    with open(template_path, 'r', encoding='utf-8') as f:
        txt = f.read()
    tmpl = Template(txt)
    content = tmpl.render(**context)

    out_path = os.path.join(GENERATED_DIR, output_name)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(content)
    return out_path


# ------------------ Routes ------------------

@app.route('/', methods=['GET', 'POST'])
def clarity_index():
    if request.method == 'POST':
        raw_text = request.form.get('requirements', '').strip()
        lines = [ln.strip() for ln in raw_text.split('\n') if ln.strip()]
        results = []
        for line in lines:
            label, prob = score_requirement(line)
            results.append({'text': line, 'label': label, 'prob': prob})
        return render_template('result.html', results=results, raw_text=raw_text)
    return render_template('index.html')


@app.route('/project', methods=['GET'])
def project_form():
    return render_template('project_form.html')


@app.route('/generate_docs', methods=['POST'])
def generate_docs():
    project_name = request.form.get('project_name', '').strip() or 'Project'
    description = request.form.get('description', '').strip()
    objectives = request.form.get('objectives', '').strip()
    team_size = request.form.get('team_size', '').strip()
    duration = request.form.get('duration', '').strip()
    domain = request.form.get('domain', '').strip()
    raw_requirements = request.form.get('requirements', '').strip()

    requirements = [ln.strip() for ln in raw_requirements.split('\n') if ln.strip()]

    ctx = {
        'project_name': project_name,
        'description': description,
        'objectives': objectives,
        'team_size': team_size,
        'duration': duration,
        'domain': domain,
        'requirements': requirements,
    }

    ts = datetime.now().strftime('%Y%m%d_%H%M%S')

    srs_file = f"{project_name}_SRS_{ts}.txt"
    plan_file = f"{project_name}_Plan_{ts}.txt"
    risk_file = f"{project_name}_Risk_{ts}.txt"
    status_file = f"{project_name}_Status_{ts}.txt"

    srs_path = render_text_template('srs_template.txt', ctx, srs_file)
    plan_path = render_text_template('plan_template.txt', ctx, plan_file)
    risk_path = render_text_template('risk_template.txt', ctx, risk_file)
    status_path = render_text_template('status_template.txt', ctx, status_file)

    docs = [
        {'name': 'SRS', 'filename': os.path.basename(srs_path)},
        {'name': 'Project Plan', 'filename': os.path.basename(plan_path)},
        {'name': 'Risk Register', 'filename': os.path.basename(risk_path)},
        {'name': 'Status Report', 'filename': os.path.basename(status_path)},
    ]

    return render_template('project_documents.html', project_name=project_name, docs=docs)


@app.route('/download_doc/<filename>')
def download_doc(filename):
    return send_from_directory(GENERATED_DIR, filename, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True)
