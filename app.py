from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64
from models import db, User, Vaccine, Inventory, Appointment, VaccinationRecord, ObservationRecord, AdverseReaction, Reminder

app = Flask(__name__)
app.config['SECRET_KEY'] = 'vaccine-system-secret-key-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vaccine_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('登录成功！', 'success')
            return redirect(url_for('index'))
        else:
            flash('用户名或密码错误！', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('已退出登录！', 'info')
    return redirect(url_for('login'))

# 疫苗库存管理
@app.route('/inventory')
@login_required
def inventory():
    vaccines = Vaccine.query.all()
    inventory_items = Inventory.query.all()
    return render_template('inventory.html', vaccines=vaccines, inventory_items=inventory_items)

@app.route('/add_vaccine', methods=['POST'])
@login_required
def add_vaccine():
    try:
        name = request.form.get('name', '').strip()
        manufacturer = request.form.get('manufacturer', '').strip()
        type = request.form.get('type', '').strip()
        
        if not all([name, manufacturer, type]):
            flash('请填写所有必填字段！', 'danger')
            return redirect(url_for('inventory'))
        
        doses_required = int(request.form.get('doses_required', 1))
        interval_days = int(request.form.get('interval_days', 0))
        
        vaccine = Vaccine(
            name=name,
            manufacturer=manufacturer,
            type=type,
            doses_required=doses_required,
            interval_days=interval_days
        )
        db.session.add(vaccine)
        db.session.commit()
        flash('疫苗信息添加成功！', 'success')
    except ValueError as e:
        db.session.rollback()
        flash('请输入有效的数字！', 'danger')
    except Exception as e:
        db.session.rollback()
        flash(f'添加失败：{str(e)}', 'danger')
    return redirect(url_for('inventory'))

@app.route('/add_inventory', methods=['POST'])
@login_required
def add_inventory():
    try:
        vaccine_id = request.form.get('vaccine_id', '')
        batch_number = request.form.get('batch_number', '').strip()
        quantity_str = request.form.get('quantity', '0')
        expiration_date_str = request.form.get('expiration_date', '')
        
        if not all([vaccine_id, batch_number, quantity_str, expiration_date_str]):
            flash('请填写所有必填字段！', 'danger')
            return redirect(url_for('inventory'))
        
        vaccine_id = int(vaccine_id)
        quantity = int(quantity_str)
        if quantity <= 0:
            flash('数量必须大于0！', 'danger')
            return redirect(url_for('inventory'))
        
        expiration_date = datetime.strptime(expiration_date_str, '%Y-%m-%d')
        
        vaccine = Vaccine.query.get(vaccine_id)
        if not vaccine:
            flash('选择的疫苗不存在！', 'danger')
            return redirect(url_for('inventory'))
        
        inventory = Inventory(
            vaccine_id=vaccine_id,
            batch_number=batch_number,
            quantity=quantity,
            available_quantity=quantity,
            expiration_date=expiration_date
        )
        db.session.add(inventory)
        db.session.commit()
        flash('库存添加成功！', 'success')
    except ValueError as e:
        db.session.rollback()
        flash('请输入有效的数字和日期格式！', 'danger')
    except Exception as e:
        db.session.rollback()
        flash(f'添加失败：{str(e)}', 'danger')
    return redirect(url_for('inventory'))

# 预约登记
@app.route('/appointments')
@login_required
def appointments():
    appointments = Appointment.query.order_by(Appointment.appointment_date.desc()).all()
    vaccines = Vaccine.query.all()
    return render_template('appointments.html', appointments=appointments, vaccines=vaccines)

@app.route('/create_appointment', methods=['POST'])
@login_required
def create_appointment():
    try:
        patient_name = request.form.get('patient_name', '').strip()
        id_card = request.form.get('id_card', '').strip()
        phone = request.form.get('phone', '').strip()
        vaccine_id_str = request.form.get('vaccine_id', '')
        appointment_date_str = request.form.get('appointment_date', '')
        time_slot = request.form.get('time_slot', '')
        dose_number_str = request.form.get('dose_number', '1')
        
        if not all([patient_name, id_card, phone, vaccine_id_str, appointment_date_str, time_slot]):
            flash('请填写所有必填字段！', 'danger')
            return redirect(url_for('appointments'))
        
        if len(id_card) != 18:
            flash('身份证号必须为18位！', 'danger')
            return redirect(url_for('appointments'))
        
        if len(phone) != 11:
            flash('手机号必须为11位！', 'danger')
            return redirect(url_for('appointments'))
        
        vaccine_id = int(vaccine_id_str)
        dose_number = int(dose_number_str)
        appointment_date = datetime.strptime(appointment_date_str, '%Y-%m-%d')
        
        vaccine = Vaccine.query.get(vaccine_id)
        if not vaccine:
            flash('选择的疫苗不存在！', 'danger')
            return redirect(url_for('appointments'))
        
        if dose_number < 1 or dose_number > vaccine.doses_required:
            flash(f'剂次必须在1到{vaccine.doses_required}之间！', 'danger')
            return redirect(url_for('appointments'))
        
        appointment = Appointment(
            patient_name=patient_name,
            id_card=id_card,
            phone=phone,
            vaccine_id=vaccine_id,
            appointment_date=appointment_date,
            time_slot=time_slot,
            dose_number=dose_number
        )
        db.session.add(appointment)
        db.session.commit()
        flash('预约登记成功！', 'success')
    except ValueError as e:
        db.session.rollback()
        flash('请输入有效的数字和日期格式！', 'danger')
    except Exception as e:
        db.session.rollback()
        flash(f'创建预约失败：{str(e)}', 'danger')
    return redirect(url_for('appointments'))

@app.route('/check_appointment', methods=['GET', 'POST'])
@login_required
def check_appointment():
    if request.method == 'POST':
        id_card = request.form.get('id_card')
        appointment = Appointment.query.filter_by(id_card=id_card, status='pending').first()
        return render_template('check_appointment.html', appointment=appointment)
    return render_template('check_appointment.html')

# 接种核验
@app.route('/vaccination')
@login_required
def vaccination():
    pending_appointments = Appointment.query.filter_by(status='pending').all()
    return render_template('vaccination.html', appointments=pending_appointments)

@app.route('/verify_vaccination/<int:appointment_id>', methods=['POST'])
@login_required
def verify_vaccination(appointment_id):
    try:
        appointment = Appointment.query.get_or_404(appointment_id)
        
        if appointment.status != 'pending':
            flash('该预约已处理！', 'warning')
            return redirect(url_for('vaccination'))
        
        # 检查疫苗库存 - 使用FIFO原则，优先选择有效期最近的批次
        inventory = Inventory.query.filter_by(
            vaccine_id=appointment.vaccine_id, 
            is_active=True
        ).filter(
            Inventory.available_quantity > 0
        ).order_by(
            Inventory.expiration_date.asc()
        ).first()
        
        if not inventory:
            flash('疫苗库存不足！', 'danger')
            return redirect(url_for('vaccination'))
        
        # 扣减库存
        inventory.available_quantity -= 1
        
        current_time = datetime.now()
        
        # 创建接种记录
        vaccination_record = VaccinationRecord(
            patient_name=appointment.patient_name,
            id_card=appointment.id_card,
            phone=appointment.phone,
            vaccine_id=appointment.vaccine_id,
            batch_number=inventory.batch_number,
            dose_number=appointment.dose_number,
            vaccination_time=current_time,
            administrator_id=current_user.id
        )
        db.session.add(vaccination_record)
        
        # flush以获取vaccination_record的id
        db.session.flush()
        
        # 更新预约状态
        appointment.status = 'vaccinated'
        appointment.vaccination_time = current_time
        
        # 创建留观记录 - 现在可以使用vaccination_record.id了
        observation = ObservationRecord(
            vaccination_record_id=vaccination_record.id,
            start_time=current_time,
            end_time=current_time + timedelta(minutes=30)
        )
        db.session.add(observation)
        
        # flush以获取observation的id
        db.session.flush()
        
        # 检查是否需要第二针提醒
        vaccine = Vaccine.query.get(appointment.vaccine_id)
        if vaccine and vaccine.doses_required > 1 and appointment.dose_number < vaccine.doses_required:
            next_dose_date = current_time + timedelta(days=vaccine.interval_days)
            reminder = Reminder(
                patient_name=appointment.patient_name,
                id_card=appointment.id_card,
                phone=appointment.phone,
                vaccine_id=appointment.vaccine_id,
                next_dose_number=appointment.dose_number + 1,
                reminder_date=next_dose_date - timedelta(days=3),
                is_sent=False
            )
            db.session.add(reminder)
        
        db.session.commit()
        flash('接种核验完成！请留观30分钟。', 'success')
        return redirect(url_for('observation', observation_id=observation.id))
        
    except Exception as e:
        db.session.rollback()
        flash(f'接种核验失败：{str(e)}', 'danger')
        return redirect(url_for('vaccination'))

# 留观计时
@app.route('/observation/<int:observation_id>')
@login_required
def observation(observation_id):
    observation = ObservationRecord.query.get_or_404(observation_id)
    return render_template('observation.html', observation=observation)

@app.route('/complete_observation/<int:observation_id>', methods=['POST'])
@login_required
def complete_observation(observation_id):
    observation = ObservationRecord.query.get_or_404(observation_id)
    observation.status = 'completed'
    observation.actual_end_time = datetime.now()
    db.session.commit()
    flash('留观完成，无异常情况！', 'success')
    return redirect(url_for('index'))

# 不良反应上报
@app.route('/adverse_reactions')
@login_required
def adverse_reactions():
    reactions = AdverseReaction.query.order_by(AdverseReaction.report_time.desc()).all()
    return render_template('adverse_reactions.html', reactions=reactions)

@app.route('/report_reaction', methods=['GET', 'POST'])
@login_required
def report_reaction():
    if request.method == 'POST':
        try:
            patient_name = request.form.get('patient_name', '').strip()
            id_card = request.form.get('id_card', '').strip()
            vaccine_name = request.form.get('vaccine_name', '').strip()
            reaction_type = request.form.get('reaction_type', '')
            severity = request.form.get('severity', '')
            description = request.form.get('description', '').strip()
            onset_time_str = request.form.get('onset_time', '')
            
            if not all([patient_name, id_card, vaccine_name, reaction_type, severity, description, onset_time_str]):
                flash('请填写所有必填字段！', 'danger')
                return render_template('report_reaction.html')
            
            if len(id_card) != 18:
                flash('身份证号必须为18位！', 'danger')
                return render_template('report_reaction.html')
            
            onset_time = datetime.strptime(onset_time_str, '%Y-%m-%d %H:%M')
            
            reaction = AdverseReaction(
                patient_name=patient_name,
                id_card=id_card,
                vaccine_name=vaccine_name,
                reaction_type=reaction_type,
                severity=severity,
                description=description,
                onset_time=onset_time,
                reporter_id=current_user.id
            )
            db.session.add(reaction)
            db.session.commit()
            flash('不良反应上报成功！', 'success')
            return redirect(url_for('adverse_reactions'))
        except ValueError as e:
            db.session.rollback()
            flash('请输入正确的日期时间格式（YYYY-MM-DD HH:MM）！', 'danger')
        except Exception as e:
            db.session.rollback()
            flash(f'上报失败：{str(e)}', 'danger')
    return render_template('report_reaction.html')

# 第二针提醒
@app.route('/reminders')
@login_required
def reminders():
    pending_reminders = Reminder.query.filter_by(is_sent=False).order_by(Reminder.reminder_date).all()
    sent_reminders = Reminder.query.filter_by(is_sent=True).order_by(Reminder.reminder_date.desc()).all()
    return render_template('reminders.html', 
                          pending_reminders=pending_reminders, 
                          sent_reminders=sent_reminders,
                          today=datetime.now().date())

@app.route('/send_reminder/<int:reminder_id>', methods=['POST'])
@login_required
def send_reminder(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    reminder.is_sent = True
    reminder.sent_time = datetime.now()
    db.session.commit()
    flash(f'已为 {reminder.patient_name} 发送第二针提醒！', 'success')
    return redirect(url_for('reminders'))

# 统计报表
@app.route('/reports')
@login_required
def reports():
    # 基本统计数据
    total_vaccinations = VaccinationRecord.query.count()
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_vaccinations = VaccinationRecord.query.filter(
        VaccinationRecord.vaccination_time >= today_start
    ).count()
    
    # 疫苗接种统计
    vaccine_stats = db.session.query(
        Vaccine.name,
        db.func.count(VaccinationRecord.id).label('count')
    ).join(Vaccine, Vaccine.id == VaccinationRecord.vaccine_id).group_by(Vaccine.name).all()
    
    # 不良反应统计
    total_reactions = AdverseReaction.query.count()
    severe_reactions = AdverseReaction.query.filter_by(severity='severe').count()
    
    # 库存统计
    total_inventory = db.session.query(db.func.sum(Inventory.available_quantity)).scalar() or 0
    
    return render_template('reports.html', 
                          total_vaccinations=total_vaccinations,
                          today_vaccinations=today_vaccinations,
                          vaccine_stats=vaccine_stats,
                          total_reactions=total_reactions,
                          severe_reactions=severe_reactions,
                          total_inventory=total_inventory)

@app.route('/vaccination_trend')
@login_required
def vaccination_trend():
    # 获取最近30天的接种数据
    start_date = (datetime.now() - timedelta(days=30)).replace(hour=0, minute=0, second=0, microsecond=0)
    
    # 查询每天的接种数量
    results = db.session.query(
        db.func.date(VaccinationRecord.vaccination_time).label('date'),
        db.func.count(VaccinationRecord.id).label('count')
    ).filter(
        VaccinationRecord.vaccination_time >= start_date
    ).group_by(
        db.func.date(VaccinationRecord.vaccination_time)
    ).order_by(
        db.func.date(VaccinationRecord.vaccination_time)
    ).all()
    
    # 转换为DataFrame
    df = pd.DataFrame(results, columns=['date', 'count'])
    df['date'] = pd.to_datetime(df['date'])
    
    # 生成图表
    plt.figure(figsize=(10, 6))
    plt.plot(df['date'], df['count'], marker='o', linewidth=2)
    plt.title('最近30天疫苗接种趋势', fontsize=14)
    plt.xlabel('日期', fontsize=12)
    plt.ylabel('接种人数', fontsize=12)
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    # 转换为base64图像
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    
    graphic = base64.b64encode(image_png)
    graphic = graphic.decode('utf-8')
    
    return render_template('vaccination_trend.html', graphic=graphic)

# 初始化数据库
with app.app_context():
    db.create_all()
    
    # 创建默认管理员用户
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@vaccine.com',
            role='admin',
            password_hash=generate_password_hash('admin123')
        )
        db.session.add(admin)
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)
