"""
MediGrace Medical Centre — Business Development Tracker
Backend: Flask + SQLAlchemy (SQLite) + Flask-Login
"""

import os, json
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, redirect, url_for, jsonify, session, abort, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import bcrypt
import csv, io

# ─── APP CONFIG ────────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'mediagrace-bd-secret-2026-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///mediagrace.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=8)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login_page'
login_manager.login_message = 'Please log in to access MediGrace BD Tracker.'

# ─── MODELS ────────────────────────────────────────────────────
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id         = db.Column(db.Integer, primary_key=True)
    username   = db.Column(db.String(80), unique=True, nullable=False)
    full_name  = db.Column(db.String(120), nullable=False)
    email      = db.Column(db.String(120), unique=True, nullable=False)
    role       = db.Column(db.String(20), default='staff')   # admin | manager | staff
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active  = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    def check_password(self, password):
        return bcrypt.checkpw(password.encode(), self.password_hash.encode())


class Company(db.Model):
    __tablename__ = 'companies'
    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(200), nullable=False)
    industry   = db.Column(db.String(100))
    country    = db.Column(db.String(100), default='Ghana')
    city       = db.Column(db.String(100))
    contact    = db.Column(db.String(120))
    email      = db.Column(db.String(120))
    phone      = db.Column(db.String(50))
    website    = db.Column(db.String(200))
    source     = db.Column(db.String(80))
    status     = db.Column(db.String(50), default='New')
    notes      = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}


class Pipeline(db.Model):
    __tablename__ = 'pipeline'
    id           = db.Column(db.Integer, primary_key=True)
    company      = db.Column(db.String(200), nullable=False)
    contact      = db.Column(db.String(120))
    stage        = db.Column(db.String(80), default='Prospecting')
    priority     = db.Column(db.String(50), default='Warm Lead')
    value        = db.Column(db.Float, default=0)
    industry     = db.Column(db.String(100))
    country      = db.Column(db.String(100))
    first_contact= db.Column(db.Date)
    last_contact = db.Column(db.Date)
    followup     = db.Column(db.Date)
    notes        = db.Column(db.Text)
    owner_id     = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at   = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    owner        = db.relationship('User', foreign_keys=[owner_id])

    def to_dict(self):
        d = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        for k in ['first_contact','last_contact','followup','created_at','updated_at']:
            if d[k]: d[k] = str(d[k])
        if self.owner: d['owner_name'] = self.owner.full_name
        return d


class Activity(db.Model):
    __tablename__ = 'activities'
    id         = db.Column(db.Integer, primary_key=True)
    company    = db.Column(db.String(200), nullable=False)
    contact    = db.Column(db.String(120))
    type       = db.Column(db.String(50))
    date       = db.Column(db.Date, default=date.today)
    outcome    = db.Column(db.String(50))
    notes      = db.Column(db.Text)
    actions    = db.Column(db.Text)
    followup   = db.Column(db.Date)
    logged_by  = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    logger     = db.relationship('User', foreign_keys=[logged_by])

    def to_dict(self):
        d = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        for k in ['date','followup','created_at']:
            if d[k]: d[k] = str(d[k])
        if self.logger: d['logged_by_name'] = self.logger.full_name
        return d


class Proposal(db.Model):
    __tablename__ = 'proposals'
    id         = db.Column(db.Integer, primary_key=True)
    ref        = db.Column(db.String(20), unique=True)
    company    = db.Column(db.String(200), nullable=False)
    contact    = db.Column(db.String(120))
    value      = db.Column(db.Float, default=0)
    date_sent  = db.Column(db.Date)
    deadline   = db.Column(db.Date)
    status     = db.Column(db.String(50), default='Pending')
    outcome    = db.Column(db.String(50), default='In Progress')
    prob       = db.Column(db.Integer, default=50)
    notes      = db.Column(db.Text)
    owner_id   = db.Column(db.Integer, db.ForeignKey('users.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    owner      = db.relationship('User', foreign_keys=[owner_id])

    def to_dict(self):
        d = {c.name: getattr(self, c.name) for c in self.__table__.columns}
        for k in ['date_sent','deadline','created_at','updated_at']:
            if d[k]: d[k] = str(d[k])
        if self.owner: d['owner_name'] = self.owner.full_name
        return d


@login_manager.user_loader
def load_user(uid):
    return User.query.get(int(uid))


# ─── SEED ──────────────────────────────────────────────────────
def seed_db():
    if User.query.count(): return
    admin = User(username='admin', full_name='BD Administrator', email='admin@mediagrace.gh', role='admin')
    admin.set_password('mediagrace2026')
    staff = User(username='bdstaff', full_name='BD Staff Member', email='staff@mediagrace.gh', role='staff')
    staff.set_password('staff2026')
    db.session.add_all([admin, staff])
    db.session.flush()

    companies = [
        Company(name='Accra General Hospital',industry='Healthcare',country='Ghana',city='Accra',contact='Dr. Kwame Asante',email='k.asante@agh.gh',phone='+233 30 222 0001',source='Referral',status='Active',notes='Key referral partner candidate',created_by=admin.id),
        Company(name='Novartis Ghana Ltd',industry='Pharmaceuticals',country='Ghana',city='Accra',contact='Ama Owusu',email='a.owusu@novartis.com',phone='+233 30 277 0002',source='Conference',status='Active',notes='Met at Med-Africa 2026',created_by=admin.id),
        Company(name='NHIA Regional Office',industry='Government',country='Ghana',city='Kumasi',contact='Mr. Yaw Boateng',email='y.boateng@nhia.gov.gh',phone='+233 32 200 0003',source='Cold Outreach',status='New',notes='Health insurance partnership',created_by=staff.id),
        Company(name='Ecobank Corporate Health',industry='Corporate',country='Ghana',city='Accra',contact='Abena Mensah',email='a.mensah@ecobank.com',phone='+233 30 288 0004',source='LinkedIn',status='Active',notes='Corporate wellness interest',created_by=admin.id),
        Company(name='USAID Ghana',industry='NGO / Development',country='Ghana',city='Accra',contact='James Carter',email='jcarter@usaid.gov',phone='+233 30 274 0005',source='Partner',status='Active',notes='Community health programme',created_by=staff.id),
    ]
    db.session.add_all(companies)
    db.session.flush()

    today = date.today()
    pipes = [
        Pipeline(company='Accra General Hospital',contact='Dr. Kwame Asante',stage='Proposal Sent',priority='Hot Lead',value=85000,industry='Healthcare',first_contact=today-timedelta(45),last_contact=today-timedelta(5),followup=today+timedelta(2),notes='Awaiting board approval.',owner_id=admin.id),
        Pipeline(company='Ecobank Corporate Health',contact='Abena Mensah',stage='Negotiation',priority='Hot Lead',value=120000,industry='Corporate',first_contact=today-timedelta(30),last_contact=today-timedelta(2),followup=today+timedelta(1),notes='Pricing finalisation.',owner_id=admin.id),
        Pipeline(company='NHIA Regional Office',contact='Mr. Yaw Boateng',stage='Meeting Scheduled',priority='Warm Lead',value=200000,industry='Government',first_contact=today-timedelta(15),last_contact=today-timedelta(6),followup=today+timedelta(5),notes='Site visit next week.',owner_id=staff.id),
        Pipeline(company='Novartis Ghana Ltd',contact='Ama Owusu',stage='Outreach',priority='Warm Lead',value=50000,industry='Pharmaceuticals',first_contact=today-timedelta(7),last_contact=today-timedelta(7),followup=today+timedelta(8),notes='Awaiting response.',owner_id=staff.id),
        Pipeline(company='USAID Ghana',contact='James Carter',stage='Prospecting',priority='Cold Lead',value=300000,industry='NGO / Development',first_contact=today-timedelta(3),last_contact=today-timedelta(3),followup=today+timedelta(14),notes='Research phase.',owner_id=staff.id),
    ]
    db.session.add_all(pipes)

    acts = [
        Activity(company='Ecobank Corporate Health',contact='Abena Mensah',type='Meeting',date=today-timedelta(2),outcome='Positive',notes='In-person at their HQ. Pricing progressed.',actions='Send final pricing sheet by Friday',followup=today+timedelta(1),logged_by=admin.id),
        Activity(company='Accra General Hospital',contact='Dr. Kwame Asante',type='Call',date=today-timedelta(5),outcome='Positive',notes='Board meeting scheduled for proposal review.',actions='Prepare Q&A document',followup=today+timedelta(2),logged_by=admin.id),
        Activity(company='NHIA Regional Office',contact='Mr. Yaw Boateng',type='Email',date=today-timedelta(6),outcome='Neutral',notes='Sent meeting confirmation and agenda.',actions='Confirm site visit logistics',followup=today+timedelta(5),logged_by=staff.id),
        Activity(company='Novartis Ghana Ltd',contact='Ama Owusu',type='LinkedIn',date=today-timedelta(7),outcome='Neutral',notes='Connected. Shared capability statement.',actions='Send formal intro email',followup=today+timedelta(8),logged_by=staff.id),
        Activity(company='USAID Ghana',contact='James Carter',type='Email',date=today-timedelta(3),outcome='Neutral',notes='Intro email sent with brochure.',actions='Follow up in 5 days',followup=today+timedelta(14),logged_by=staff.id),
    ]
    db.session.add_all(acts)

    props = [
        Proposal(ref='MG-P001',company='Accra General Hospital',contact='Dr. Kwame Asante',value=85000,date_sent=today-timedelta(12),deadline=today+timedelta(3),status='Pending',outcome='In Progress',prob=70,notes='Specialist referral agreement',owner_id=admin.id),
        Proposal(ref='MG-P002',company='Ecobank Corporate Health',contact='Abena Mensah',value=120000,date_sent=today-timedelta(20),deadline=today+timedelta(1),status='Under Review',outcome='In Progress',prob=80,notes='Annual corporate retainer',owner_id=admin.id),
        Proposal(ref='MG-P003',company='Stanbic Health Plan',contact='Efua Darko',value=45000,date_sent=today-timedelta(45),deadline=today-timedelta(10),status='Accepted',outcome='Won',prob=100,notes='Diagnostic partnership — signed',owner_id=staff.id),
        Proposal(ref='MG-P004',company='MTN Ghana',contact='Kofi Asare',value=30000,date_sent=today-timedelta(60),deadline=today-timedelta(20),status='Rejected',outcome='Lost',prob=0,notes='Budget constraints cited',owner_id=staff.id),
    ]
    db.session.add_all(props)
    db.session.commit()
    print("✓ Database seeded with sample data")


# ─── AUTH ROUTES ───────────────────────────────────────────────
@app.route('/login', methods=['GET','POST'])
def login_page():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    error = None
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        password = request.form.get('password','')
        user = User.query.filter_by(username=username, is_active=True).first()
        if user and user.check_password(password):
            login_user(user, remember=True)
            session.permanent = True
            return redirect(url_for('index'))
        error = 'Invalid username or password.'
    return render_template('login.html', error=error)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login_page'))


# ─── MAIN APP ──────────────────────────────────────────────────
@app.route('/')
@login_required
def index():
    return render_template('app.html', user=current_user)


# ─── API: DASHBOARD ────────────────────────────────────────────
@app.route('/api/dashboard')
@login_required
def api_dashboard():
    today = date.today()
    week_end = today + timedelta(7)

    total_companies = Company.query.count()
    active_pipeline = Pipeline.query.filter(Pipeline.stage.notin_(['Closed Won','Closed Lost'])).count()
    pending_proposals = Proposal.query.filter(Proposal.status.in_(['Pending','Under Review'])).count()

    followups_due = Pipeline.query.filter(
        Pipeline.followup != None,
        Pipeline.followup <= week_end
    ).count()

    stage_counts = {}
    for stage in ['Prospecting','Outreach','Meeting Scheduled','Proposal Sent','Negotiation','Closed Won','Closed Lost']:
        stage_counts[stage] = Pipeline.query.filter_by(stage=stage).count()

    recent_activities = [a.to_dict() for a in Activity.query.order_by(Activity.date.desc(), Activity.created_at.desc()).limit(6).all()]

    overdue_fu = Pipeline.query.filter(Pipeline.followup < today, Pipeline.followup != None).order_by(Pipeline.followup).limit(5).all()
    upcoming_fu = Pipeline.query.filter(Pipeline.followup >= today, Pipeline.followup <= week_end).order_by(Pipeline.followup).limit(5).all()

    prop_status = {}
    for s in ['Pending','Under Review','Accepted','Rejected','Revised']:
        prop_status[s] = Proposal.query.filter_by(status=s).count()

    total_pipe_value = db.session.query(db.func.sum(Pipeline.value)).filter(Pipeline.stage.notin_(['Closed Won','Closed Lost'])).scalar() or 0
    won_value = db.session.query(db.func.sum(Proposal.value)).filter_by(outcome='Won').scalar() or 0

    return jsonify({
        'kpis': {
            'companies': total_companies,
            'pipeline': active_pipeline,
            'proposals_pending': pending_proposals,
            'followups_due': followups_due,
            'pipeline_value': total_pipe_value,
            'won_value': won_value
        },
        'stage_counts': stage_counts,
        'recent_activities': recent_activities,
        'overdue_followups': [p.to_dict() for p in overdue_fu],
        'upcoming_followups': [p.to_dict() for p in upcoming_fu],
        'proposal_status': prop_status
    })


# ─── API: COMPANIES ────────────────────────────────────────────
@app.route('/api/companies', methods=['GET'])
@login_required
def api_companies():
    q = request.args.get('q','')
    query = Company.query
    if q:
        query = query.filter(db.or_(Company.name.ilike(f'%{q}%'), Company.contact.ilike(f'%{q}%'), Company.industry.ilike(f'%{q}%')))
    companies = query.order_by(Company.name).all()
    return jsonify([c.to_dict() for c in companies])

@app.route('/api/companies', methods=['POST'])
@login_required
def api_company_create():
    d = request.json
    if not d.get('name'): return jsonify({'error':'Company name required'}), 400
    c = Company(created_by=current_user.id, **{k:v for k,v in d.items() if k in [col.name for col in Company.__table__.columns] and k not in ['id','created_by','created_at','updated_at']})
    db.session.add(c); db.session.commit()
    return jsonify(c.to_dict()), 201

@app.route('/api/companies/<int:cid>', methods=['PUT'])
@login_required
def api_company_update(cid):
    c = Company.query.get_or_404(cid)
    d = request.json
    for k,v in d.items():
        if hasattr(c,k) and k not in ['id','created_by','created_at']: setattr(c,k,v)
    c.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(c.to_dict())

@app.route('/api/companies/<int:cid>', methods=['DELETE'])
@login_required
def api_company_delete(cid):
    if current_user.role not in ['admin','manager']: abort(403)
    c = Company.query.get_or_404(cid)
    db.session.delete(c); db.session.commit()
    return jsonify({'ok':True})


# ─── API: PIPELINE ─────────────────────────────────────────────
@app.route('/api/pipeline', methods=['GET'])
@login_required
def api_pipeline():
    stage = request.args.get('stage')
    query = Pipeline.query
    if stage and stage != 'all': query = query.filter_by(stage=stage)
    items = query.order_by(Pipeline.followup).all()
    return jsonify([p.to_dict() for p in items])

@app.route('/api/pipeline', methods=['POST'])
@login_required
def api_pipeline_create():
    d = request.json
    if not d.get('company'): return jsonify({'error':'Company required'}), 400
    p = Pipeline(owner_id=current_user.id)
    for k,v in d.items():
        if hasattr(p,k) and k not in ['id','owner_id','created_at','updated_at']:
            if k in ['first_contact','last_contact','followup'] and v:
                setattr(p, k, date.fromisoformat(v))
            else:
                setattr(p, k, v)
    p.last_contact = p.first_contact or date.today()
    db.session.add(p); db.session.commit()
    return jsonify(p.to_dict()), 201

@app.route('/api/pipeline/<int:pid>', methods=['PUT'])
@login_required
def api_pipeline_update(pid):
    p = Pipeline.query.get_or_404(pid)
    d = request.json
    for k,v in d.items():
        if hasattr(p,k) and k not in ['id','owner_id','created_at']:
            if k in ['first_contact','last_contact','followup'] and v:
                setattr(p,k,date.fromisoformat(v))
            else:
                setattr(p,k,v)
    p.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(p.to_dict())

@app.route('/api/pipeline/<int:pid>', methods=['DELETE'])
@login_required
def api_pipeline_delete(pid):
    if current_user.role not in ['admin','manager']: abort(403)
    p = Pipeline.query.get_or_404(pid)
    db.session.delete(p); db.session.commit()
    return jsonify({'ok':True})


# ─── API: ACTIVITIES ───────────────────────────────────────────
@app.route('/api/activities', methods=['GET'])
@login_required
def api_activities():
    type_filter = request.args.get('type')
    query = Activity.query
    if type_filter and type_filter != 'all': query = query.filter_by(type=type_filter)
    items = query.order_by(Activity.date.desc(), Activity.created_at.desc()).all()
    return jsonify([a.to_dict() for a in items])

@app.route('/api/activities', methods=['POST'])
@login_required
def api_activity_create():
    d = request.json
    if not d.get('company'): return jsonify({'error':'Company required'}), 400
    a = Activity(logged_by=current_user.id)
    for k,v in d.items():
        if hasattr(a,k) and k not in ['id','logged_by','created_at']:
            if k in ['date','followup'] and v:
                setattr(a,k,date.fromisoformat(v))
            else:
                setattr(a,k,v)
    db.session.add(a); db.session.commit()
    return jsonify(a.to_dict()), 201

@app.route('/api/activities/<int:aid>', methods=['DELETE'])
@login_required
def api_activity_delete(aid):
    a = Activity.query.get_or_404(aid)
    if current_user.role not in ['admin','manager'] and a.logged_by != current_user.id: abort(403)
    db.session.delete(a); db.session.commit()
    return jsonify({'ok':True})


# ─── API: PROPOSALS ────────────────────────────────────────────
@app.route('/api/proposals', methods=['GET'])
@login_required
def api_proposals():
    items = Proposal.query.order_by(Proposal.date_sent.desc()).all()
    total = sum(p.value for p in items)
    weighted = sum(p.value * p.prob/100 for p in items)
    return jsonify({'proposals':[p.to_dict() for p in items], 'total_value':total, 'weighted_value':weighted})

@app.route('/api/proposals', methods=['POST'])
@login_required
def api_proposal_create():
    d = request.json
    if not d.get('company'): return jsonify({'error':'Company required'}), 400
    count = Proposal.query.count()
    ref = f"MG-P{str(count+1).zfill(3)}"
    p = Proposal(ref=ref, owner_id=current_user.id)
    for k,v in d.items():
        if hasattr(p,k) and k not in ['id','ref','owner_id','created_at','updated_at']:
            if k in ['date_sent','deadline'] and v:
                setattr(p,k,date.fromisoformat(v))
            else:
                setattr(p,k,v)
    db.session.add(p); db.session.commit()
    return jsonify(p.to_dict()), 201

@app.route('/api/proposals/<int:pid>', methods=['PUT'])
@login_required
def api_proposal_update(pid):
    p = Proposal.query.get_or_404(pid)
    d = request.json
    for k,v in d.items():
        if hasattr(p,k) and k not in ['id','ref','owner_id','created_at']:
            if k in ['date_sent','deadline'] and v:
                setattr(p,k,date.fromisoformat(v))
            else:
                setattr(p,k,v)
    p.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(p.to_dict())

@app.route('/api/proposals/<int:pid>', methods=['DELETE'])
@login_required
def api_proposal_delete(pid):
    if current_user.role not in ['admin','manager']: abort(403)
    p = Proposal.query.get_or_404(pid)
    db.session.delete(p); db.session.commit()
    return jsonify({'ok':True})


# ─── API: FOLLOW-UPS ───────────────────────────────────────────
@app.route('/api/followups')
@login_required
def api_followups():
    today = date.today()
    week_end = today + timedelta(7)
    month_end = today + timedelta(30)
    overdue   = [p.to_dict() for p in Pipeline.query.filter(Pipeline.followup < today, Pipeline.followup != None).order_by(Pipeline.followup).all()]
    this_week = [p.to_dict() for p in Pipeline.query.filter(Pipeline.followup >= today, Pipeline.followup <= week_end).order_by(Pipeline.followup).all()]
    upcoming  = [p.to_dict() for p in Pipeline.query.filter(Pipeline.followup > week_end, Pipeline.followup <= month_end).order_by(Pipeline.followup).all()]
    return jsonify({'overdue':overdue,'this_week':this_week,'upcoming':upcoming})


# ─── API: REPORT DATA ──────────────────────────────────────────
@app.route('/api/report')
@login_required
def api_report():
    period = request.args.get('period','month')
    today = date.today()

    if period == 'week':
        start = today - timedelta(days=today.weekday())
    elif period == 'month':
        start = today.replace(day=1)
    elif period == 'quarter':
        q = (today.month-1)//3
        start = date(today.year, q*3+1, 1)
    else:
        start = date(today.year, 1, 1)

    pipeline_all = [p.to_dict() for p in Pipeline.query.order_by(Pipeline.followup).all()]
    proposals_all = [p.to_dict() for p in Proposal.query.order_by(Proposal.date_sent.desc()).all()]
    activities_period = [a.to_dict() for a in Activity.query.filter(Activity.date >= start).order_by(Activity.date.desc()).all()]

    total_pipe_val  = sum(p['value'] or 0 for p in pipeline_all if p['stage'] not in ['Closed Won','Closed Lost'])
    won_val         = sum(p['value'] or 0 for p in proposals_all if p['outcome']=='Won')
    weighted_val    = sum((p['value'] or 0)*(p['prob'] or 0)/100 for p in proposals_all)

    return jsonify({
        'period': period,
        'start': str(start),
        'end': str(today),
        'pipeline': pipeline_all,
        'proposals': proposals_all,
        'activities': activities_period,
        'companies_count': Company.query.count(),
        'total_pipeline_value': total_pipe_val,
        'won_value': won_val,
        'weighted_value': weighted_val,
        'stage_counts': {s: Pipeline.query.filter_by(stage=s).count() for s in ['Prospecting','Outreach','Meeting Scheduled','Proposal Sent','Negotiation','Closed Won','Closed Lost']},
    })


# ─── EXPORT CSV ────────────────────────────────────────────────
@app.route('/api/export/<string:model>')
@login_required
def api_export(model):
    si = io.StringIO()
    writer = csv.writer(si)
    if model == 'companies':
        writer.writerow(['Name','Industry','Country','City','Contact','Email','Phone','Source','Status','Notes'])
        for c in Company.query.all():
            writer.writerow([c.name,c.industry,c.country,c.city,c.contact,c.email,c.phone,c.source,c.status,c.notes])
    elif model == 'pipeline':
        writer.writerow(['Company','Contact','Stage','Priority','Value (GHS)','First Contact','Follow-Up','Notes'])
        for p in Pipeline.query.all():
            writer.writerow([p.company,p.contact,p.stage,p.priority,p.value,p.first_contact,p.followup,p.notes])
    elif model == 'proposals':
        writer.writerow(['Ref','Company','Contact','Value (GHS)','Date Sent','Deadline','Status','Win %','Outcome','Notes'])
        for p in Proposal.query.all():
            writer.writerow([p.ref,p.company,p.contact,p.value,p.date_sent,p.deadline,p.status,p.prob,p.outcome,p.notes])
    else:
        return jsonify({'error':'Unknown model'}), 400
    output = si.getvalue()
    return app.response_class(output, mimetype='text/csv', headers={'Content-Disposition': f'attachment;filename=MediGrace_{model}_{today_str()}.csv'})

def today_str(): return date.today().isoformat()


# ─── ADMIN: USER MANAGEMENT ────────────────────────────────────
@app.route('/api/users', methods=['GET'])
@login_required
def api_users():
    if current_user.role != 'admin': abort(403)
    return jsonify([{'id':u.id,'username':u.username,'full_name':u.full_name,'email':u.email,'role':u.role,'is_active':u.is_active} for u in User.query.all()])

@app.route('/api/users', methods=['POST'])
@login_required
def api_user_create():
    if current_user.role != 'admin': abort(403)
    d = request.json
    if User.query.filter_by(username=d['username']).first(): return jsonify({'error':'Username already exists'}), 400
    u = User(username=d['username'], full_name=d['full_name'], email=d['email'], role=d.get('role','staff'))
    u.set_password(d['password'])
    db.session.add(u); db.session.commit()
    return jsonify({'ok':True,'id':u.id}), 201

@app.route('/api/users/<int:uid>', methods=['PUT'])
@login_required
def api_user_update(uid):
    if current_user.role != 'admin': abort(403)
    u = User.query.get_or_404(uid)
    d = request.json
    for k in ['full_name','email','role','is_active']:
        if k in d: setattr(u,k,d[k])
    if 'password' in d and d['password']: u.set_password(d['password'])
    db.session.commit()
    return jsonify({'ok':True})


# ─── ENTRY POINT ───────────────────────────────────────────────
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_db()
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    print(f"\n{'='*50}")
    print(f"  MediGrace BD Tracker")
    print(f"  Running on http://localhost:{port}")
    print(f"  Admin login: admin / mediagrace2026")
    print(f"  Staff login: bdstaff / staff2026")
    print(f"{'='*50}\n")
    app.run(host='0.0.0.0', port=port, debug=debug)
