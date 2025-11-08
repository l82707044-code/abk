from flask import Flask, request, render_template_string, redirect, url_for

app = Flask(__name__)

# --- Data ---
BILANS_TEXT = {
    'mineure': {
        'ASA I': {'FNS':'pas systématiquement','Hémostase':'pas systématiquement',
                  'Fonction rénale':'pas systématiquement','ECG':'pas systématiquement',
                  'Fonction pulmonaire / gaz du sang artériel':'pas systématiquement'},
        'ASA II': {'FNS':'pas systématiquement','Hémostase':'pas systématiquement',
                   'Fonction rénale':'pas systématiquement','ECG':'pas systématiquement',
                   'Fonction pulmonaire / gaz du sang artériel':'pas systématiquement'},
        'ASA III/IV': {'FNS':'pas systématiquement','Hémostase':'pas systématiquement',
                       'Fonction rénale':'Envisager chez les personnes à risque d\'IRA',
                       'ECG':'Envisagez si aucun résultat d\'ECG n\'est disponible depuis les 12 derniers mois',
                       'Fonction pulmonaire / gaz du sang artériel':'pas systématiquement'}
    },
    'moderee': {
        'ASA I': {'FNS':'pas systématiquement','Hémostase':'pas systématiquement',
                  'Fonction rénale':'pas systématiquement','ECG':'pas systématiquement',
                  'Fonction pulmonaire / gaz du sang artériel':'pas systématiquement'},
        'ASA II': {'FNS':'pas systématiquement','Hémostase':'pas systématiquement',
                   'Fonction rénale':'Envisager pour les personnes atteintes de maladies cardiovasculaires ou rénales si des symptômes n\'ont pas été récemment investigués',
                   'ECG':'Envisager pour les personnes atteintes de maladies cardiovasculaires, rénales ou diabète',
                   'Fonction pulmonaire / gaz du sang artériel':'pas systématiquement'},
        'ASA III/IV': {'FNS':'Envisager selon pathologie','Hémostase':'Envisager selon pathologie',
                       'Fonction rénale':'OUI proposer','ECG':'OUI proposer',
                       'Fonction pulmonaire / gaz du sang artériel':'Envisager avec anesthésiste'}
    },
    'majeure': {
        'ASA I': {'FNS':'Oui','Hémostase':'pas systématiquement',
                  'Fonction rénale':'Envisager chez les personnes à risque d\'IRA',
                  'ECG':'Envisager pour les >65 ans si aucun résultat récent',
                  'Fonction pulmonaire / gaz du sang artériel':'pas systématiquement'},
        'ASA II': {'FNS':'Oui','Hémostase':'pas systématiquement',
                   'Fonction rénale':'OUI proposer','ECG':'OUI proposer',
                   'Fonction pulmonaire / gaz du sang artériel':'pas systématiquement'},
        'ASA III/IV': {'FNS':'Oui','Hémostase':'Envisager selon pathologie',
                       'Fonction rénale':'OUI proposer','ECG':'OUI proposer',
                       'Fonction pulmonaire / gaz du sang artériel':'Envisager avec anesthésiste'}
    }
}

# --- Helper ---
def get_comorbidity_exams(diabete, cardiac, renal):
    exams = []
    if diabete=='yes': exams.append('HbA1c')
    if cardiac=='yes': exams.extend(['Échocardiographie','ECG','Troponine'])
    if renal=='yes': exams.extend(['Ionogramme','Créatinine','Clairance','Urée'])
    seen=set(); out=[]
    for x in exams:
        if x not in seen: seen.add(x); out.append(x)
    return out

# --- Base Template ---
BASE = '''
<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bilans préopératoires ASA</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
<link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
<style>
body { background:#f0f2f5; font-family:"Poppins",sans-serif; }
h2 { font-weight:700; text-align:center; margin-bottom:30px; }
.stepper { display:flex; justify-content:center; align-items:center; flex-wrap:wrap; margin-bottom:40px; gap:10px; }
.step { position:relative; flex:1; min-width:80px; text-align:center; cursor:default; }
.step:before { content:""; position:absolute; top:12px; left:-50%; width:100%; height:4px; background:#ddd; z-index:-1; }
.step:first-child:before { width:50%; left:50%; }
.step:last-child:before { display:none; }
.step-circle { width:32px; height:32px; border-radius:50%; display:inline-flex; justify-content:center; align-items:center; background:#ddd; color:#fff; margin-bottom:5px; font-weight:700; transition:all 0.3s ease; }
.step.active .step-circle { background:#0d6efd; transform:scale(1.2);}
.step.completed .step-circle { background:#0d6efd; }
.step-label { font-size:0.85rem; font-weight:500; }
.card-option { border-radius:15px; cursor:pointer; transition:all 0.3s ease; background:#fff; min-height:150px; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; text-align:center; padding:20px; }
.card-option:hover { transform:scale(1.05); box-shadow:0 8px 20px rgba(0,0,0,0.15);}
.card-option.active { background: linear-gradient(135deg, #0d6efd, #3a8dff); color:white;}
.card-icon { font-size:2.8rem; transition: transform 0.3s ease; }
.card-option.active .card-icon { transform:scale(1.2); }
.badge-status { display:inline-block; font-size:0.85rem; font-weight:600; padding:0.4em 0.8em; border-radius:12px; background:#f0f0f0; color:#333; transition: all 0.3s ease; }
.card-option.active .badge-status { background: rgba(255,255,255,0.3); color:#fff; }
.btn-lg i { margin-right:5px; }
@media(max-width:768px){ .card-option{ min-width:100px; padding:15px; } }
</style>
</head>
<body>
<div class="container py-5">
{% if stepper %}
<div class="stepper">
  {% for num, title, icon in stepper %}
    <div class="step {% if num <= current_step %}active{% endif %} {% if num < current_step %}completed{% endif %}">
      <div class="step-circle"><i class="fa {{icon}}"></i></div>
      <div class="step-label">{{title}}</div>
    </div>
  {% endfor %}
</div>
{% endif %}
{% block content %}{% endblock %}
</div>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

from jinja2 import DictLoader
app.jinja_loader = DictLoader({'base': BASE})

# --- Templates ---
ASA_PAGE = '''
{% extends 'base' %}
{% block content %}
<form method="post">
<div class="row g-3 justify-content-center">
  {% for a in asa_list %}
  <div class="col-12 col-md-4 mb-3">
    <input type="radio" name="asa" id="{{a}}" value="{{a}}" hidden required>
    <div class="card-option">
      <div class="card-icon"><i class="fa fa-user-md"></i></div>
      <strong>{{a}}</strong>
      <span class="badge-status">Sélectionner</span>
    </div>
  </div>
  {% endfor %}
</div>
<div class="text-center mt-4">
  <button class="btn btn-primary btn-lg"><i class="fa fa-arrow-right"></i> Continuer</button>
</div>
</form>
<script>
document.querySelectorAll('.card-option').forEach(card=>{
    card.addEventListener('click', ()=>{
        let parent = card.parentElement.parentElement;
        parent.querySelectorAll('.card-option').forEach(c=>c.classList.remove('active'));
        card.classList.add('active');
        let input = card.previousElementSibling;
        if(input) input.checked=true;
    });
});
</script>
{% endblock %}
'''

COMORBID_TEMPLATE = '''
{% extends 'base' %}
{% block content %}
<form method="post">
<div class="row g-3 mb-4">
  {% for field,label,icon in [('diabete','Diabète','fa-syringe'),('cardiac','Problèmes cardiaques','fa-heart-pulse'),('renal','Insuffisance rénale','fa-droplet')] %}
  <div class="col-12 col-md-4">
    <input type="hidden" name="{{field}}" id="{{field}}" value="no">
    <div class="card-option" data-target="{{field}}">
      <div class="card-icon"><i class="fa {{icon}}"></i></div>
      <strong>{{label}}</strong>
      <span class="badge-status">Activer</span>
    </div>
  </div>
  {% endfor %}
</div>

<input type="hidden" name="asa" value="{{asa}}">
<div class="text-center mt-3">
  <button class="btn btn-primary btn-lg"><i class="fa fa-arrow-right"></i> Continuer</button>
</div>
</form>
<script>
document.querySelectorAll('.card-option[data-target]').forEach(card=>{
    card.addEventListener('click', ()=>{
        const target = document.getElementById(card.dataset.target);
        target.value = card.classList.toggle('active') ? 'yes' : 'no';
    });
});
</script>
{% endblock %}
'''

SURGERY_TEMPLATE = '''
{% extends 'base' %}
{% block content %}
<form method="post">
<div class="row g-3 justify-content-center">
  {% for t,label,icon in [('mineure','Chirurgie mineure','fa-hospital-symbol'),
                          ('moderee','Chirurgie modérée','fa-hospital'),
                          ('majeure','Chirurgie majeure','fa-hospital-user')] %}
  <div class="col-12 col-md-4 mb-3">
    <input type="radio" name="type" id="{{t}}" value="{{t}}" hidden required>
    <div class="card-option">
      <div class="card-icon"><i class="fa {{icon}}"></i></div>
      <strong>{{label}}</strong>
      <span class="badge-status">Sélectionner</span>
    </div>
  </div>
  {% endfor %}
</div>
<input type="hidden" name="asa" value="{{asa}}">
<input type="hidden" name="diabete" value="{{diabete}}">
<input type="hidden" name="cardiac" value="{{cardiac}}">
<input type="hidden" name="renal" value="{{renal}}">
<input type="hidden" name="other" value="{{other}}">
<div class="text-center mt-4">
  <button class="btn btn-primary btn-lg"><i class="fa fa-arrow-right"></i> Continuer</button>
</div>
</form>
<script>
document.querySelectorAll('.card-option').forEach(card=>{
    card.addEventListener('click', ()=>{
        let parent = card.parentElement.parentElement;
        parent.querySelectorAll('.card-option').forEach(c=>c.classList.remove('active'));
        card.classList.add('active');
        let input = card.previousElementSibling;
        if(input) input.checked=true;
    });
});
</script>
{% endblock %}
'''

RESULT_TEMPLATE = '''
{% extends 'base' %}
{% block content %}
<div class="card shadow-sm p-4">
  <div class="card-body">
    <h3 class="card-title mb-3"><i class="fa fa-file-medical"></i> Bilan préopératoire recommandé</h3>
    <p><strong>ASA:</strong> {{asa}} &nbsp;&nbsp; <strong>Chirurgie:</strong> {{type_text}}</p>
    <div class="row g-3">
      {% for test, val in bilan.items() %}
        {% if 'pas systématiquement' not in val.lower() %}
        <div class="col-12 col-md-6">
          <div class="card p-3 shadow-sm {% if 'oui' in val.lower() %}border-success{% else %}border-warning{% endif %}">
            <div class="d-flex align-items-center gap-2">
              {% if 'oui' in val.lower() %}
              <i class="fa fa-check-circle text-success"></i>
              {% else %}
              <i class="fa fa-exclamation-triangle text-warning"></i>
              {% endif %}
              <strong>{{test}}</strong>: {{val}}
            </div>
          </div>
        </div>
        {% endif %}
      {% endfor %}
    </div>
    {% if comorbidity_exams %}
    <h5 class="mt-4">Examens supplémentaires liés aux comorbidités:</h5>
    <div class="d-flex flex-wrap gap-2">
      {% for e in comorbidity_exams %}
        <span class="badge bg-info text-dark badge-test"><i class="fa fa-flask me-1"></i>{{e}}</span>
      {% endfor %}
    </div>
    {% endif %}
    <div class="text-center mt-4">
      <a class="btn btn-outline-secondary btn-lg" href="/"><i class="fa fa-rotate-left"></i> Nouvelle évaluation</a>
    </div>
  </div>
</div>
{% endblock %}
'''

# --- Routes ---
@app.route('/', methods=['GET','POST'])
def index():
    if request.method=='POST':
        asa = request.form.get('asa')
        return redirect(url_for('comorbidites', asa=asa))
    return render_template_string(ASA_PAGE, asa_list=['ASA I','ASA II','ASA III/IV'],
                                  stepper=[(1,'ASA','fa-user-md'),(2,'Comorbidités','fa-heart-pulse'),
                                           (3,'Chirurgie','fa-hospital'),(4,'Résultat','fa-file-medical')],
                                  current_step=1)

@app.route('/comorbidites', methods=['GET','POST'])
def comorbidites():
    asa = request.args.get('asa') or request.form.get('asa')
    if request.method=='POST':
        return redirect(url_for('chirurgie',
            asa=request.form.get('asa'),
            diabete=request.form.get('diabete'),
            cardiac=request.form.get('cardiac'),
            renal=request.form.get('renal'),
            other=request.form.get('other')))
    return render_template_string(COMORBID_TEMPLATE, asa=asa,
                                  stepper=[(1,'ASA','fa-user-md'),(2,'Comorbidités','fa-heart-pulse'),
                                           (3,'Chirurgie','fa-hospital'),(4,'Résultat','fa-file-medical')],
                                  current_step=2)

@app.route('/chirurgie', methods=['GET','POST'])
def chirurgie():
    if request.method=='POST':
        # Directly render result to avoid losing POST data
        return resultat()
    return render_template_string(SURGERY_TEMPLATE,
                                  asa=request.args.get('asa'),
                                  diabete=request.args.get('diabete'),
                                  cardiac=request.args.get('cardiac'),
                                  renal=request.args.get('renal'),
                                  other=request.args.get('other'),
                                  stepper=[(1,'ASA','fa-user-md'),(2,'Comorbidités','fa-heart-pulse'),
                                           (3,'Chirurgie','fa-hospital'),(4,'Résultat','fa-file-medical')],
                                  current_step=3)

@app.route('/resultat', methods=['GET','POST'])
def resultat():
    data = request.form if request.method=='POST' else request.args
    asa = data.get('asa')
    type_chirurgie = data.get('type')
    diabete = data.get('diabete')
    cardiac = data.get('cardiac')
    renal = data.get('renal')
    other = data.get('other')
    bilan = BILANS_TEXT.get(type_chirurgie, {}).get(asa, {})
    comorbidity_exams = get_comorbidity_exams(diabete, cardiac, renal)
    type_text = {'mineure':'Chirurgie mineure','moderee':'Chirurgie modérée','majeure':'Chirurgie majeure'}.get(type_chirurgie, '')
    return render_template_string(RESULT_TEMPLATE,
                                  asa=asa,
                                  type_text=type_text,
                                  bilan=bilan,
                                  comorbidity_exams=comorbidity_exams,
                                  stepper=[(1,'ASA','fa-user-md'),(2,'Comorbidités','fa-heart-pulse'),
                                           (3,'Chirurgie','fa-hospital'),(4,'Résultat','fa-file-medical')],
                                  current_step=4)

if __name__=='__main__':
    app.run( host='0.0.0.0',debug=True)
