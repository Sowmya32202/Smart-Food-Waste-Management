import os, secrets, qrcode
from datetime import datetime
from functools import wraps
from flask import Flask,request,redirect,url_for,session,flash,render_template_string,abort
from werkzeug.security import generate_password_hash,check_password_hash
from dotenv import load_dotenv
from database import connect
from matching import score
load_dotenv()
app=Flask(__name__); app.secret_key=os.getenv("SECRET_KEY","change-me")
def rows(sql,p=()):
 c=connect(); q=c.cursor(dictionary=True); q.execute(sql,p); x=q.fetchall(); q.close(); c.close(); return x
def row(sql,p=()):
 x=rows(sql,p); return x[0] if x else None
def run(sql,p=()):
 c=connect(); q=c.cursor(); q.execute(sql,p); c.commit(); i=q.lastrowid; q.close(); c.close(); return i
def auth(f):
 @wraps(f)
 def w(*a,**k):
  if not session.get('uid'): return redirect(url_for('login'))
  return f(*a,**k)
 return w
def roles(*r):
 def dec(f):
  @wraps(f)
  @auth
  def w(*a,**k):
   if session.get('role') not in r: abort(403)
   return f(*a,**k)
  return w
 return dec
BASE="""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>FoodBridge</title><link href=https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css rel=stylesheet><link href=/static/style.css rel=stylesheet></head><body><nav class='navbar navbar-dark bg-success px-4'><a class='navbar-brand' href='/'>FoodBridge</a><div>{% if session.get('uid') %}{{session.get('name')}} · {{session.get('role')}} <a class='btn btn-light btn-sm' href='/dashboard'>Dashboard</a> <a class='btn btn-outline-light btn-sm' href='/logout'>Logout</a>{% else %}<a class='btn btn-light btn-sm' href='/login'>Login</a> <a class='btn btn-outline-light btn-sm' href='/register'>Register</a>{% endif %}</div></nav><main class='container py-4'>{% for c,m in get_flashed_messages(with_categories=true) %}<div class='alert alert-{{c}}'>{{m}}</div>{% endfor %}"""
END="</main></body></html>"
def page(body,**kw):
 return render_template_string(BASE+body+END,**kw)
@app.route('/')
def home():
 s=row("SELECT (SELECT COUNT(*) FROM donations) d,(SELECT COUNT(*) FROM users WHERE role='ngo') n,(SELECT COUNT(*) FROM deliveries WHERE status='delivered') done")
 return page("<section class='hero p-5 rounded text-white'><h1>Good food deserves a better destination.</h1><p>Connect restaurants, NGOs and volunteers to redistribute surplus food.</p><a class='btn btn-light' href='/register'>Join FoodBridge</a></section><div class='row mt-3'><div class='col stat'>Donations<h2>{{s.d}}</h2></div><div class='col stat'>NGOs<h2>{{s.n}}</h2></div><div class='col stat'>Completed deliveries<h2>{{s.done}}</h2></div></div>",s=s)
@app.route('/register',methods=['GET','POST'])
def register():
 if request.method=='POST':
  f=request.form; role=f.get('role'); pw=f.get('password','')
  if role not in ('restaurant','ngo','volunteer') or len(pw)<8:
   flash('Choose a valid role and password of at least 8 characters.','danger')
  else:
   try:
    uid=run("INSERT INTO users(name,email,password_hash,role,phone) VALUES(%s,%s,%s,%s,%s)",(f['name'],f['email'].lower(),generate_password_hash(pw),role,f.get('phone','')))
    if role=='ngo':
     run("INSERT INTO ngo_profiles(user_id,capacity,categories,latitude,longitude) VALUES(%s,%s,%s,%s,%s)",(uid,int(f.get('capacity') or 0),f.get('categories','all'),f.get('latitude') or None,f.get('longitude') or None))
    flash('Account created. Please log in.','success'); return redirect('/login')
   except Exception: flash('Registration failed. Email may already exist.','danger')
 return page("""<div class='formbox'><h2>Register</h2><form method=post><label>Name / organisation</label><input class=form-control name=name required><label>Email</label><input class=form-control name=email type=email required><label>Phone</label><input class=form-control name=phone><label>Password (8+ characters)</label><input class=form-control name=password type=password minlength=8 required><label>Role</label><select class=form-select name=role id=role required><option value=''>Choose</option><option value=restaurant>Restaurant</option><option value=ngo>NGO</option><option value=volunteer>Volunteer</option></select><div id=ngofields class=d-none><label>Capacity (meals)</label><input class=form-control name=capacity type=number value=50><label>Accepted categories (comma separated or all)</label><input class=form-control name=categories value=all><div class=row><div class=col><label>Latitude</label><input class=form-control name=latitude type=number step=any></div><div class=col><label>Longitude</label><input class=form-control name=longitude type=number step=any></div></div></div><button class='btn btn-success mt-3 w-100'>Register</button></form></div><script>role.onchange=()=>ngofields.classList.toggle('d-none',role.value!=='ngo')</script>""")
@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  u=row("SELECT * FROM users WHERE email=%s",(request.form['email'].lower(),))
  if u and check_password_hash(u['password_hash'],request.form['password']):
   session.clear(); session.update(uid=u['id'],name=u['name'],role=u['role']); return redirect('/dashboard')
  flash('Invalid email or password.','danger')
 return page("""<div class=formbox><h2>Login</h2><form method=post><label>Email</label><input class=form-control name=email type=email required><label>Password</label><input class=form-control name=password type=password required><button class='btn btn-success mt-3 w-100'>Login</button></form></div>""")
@app.route('/logout')
@auth
def logout(): session.clear(); return redirect('/')
@app.route('/dashboard')
@auth
def dashboard():
 return redirect('/'+session['role'])
@app.route('/restaurant')
@roles('restaurant')
def restaurant():
 ds=rows("SELECT * FROM donations WHERE restaurant_id=%s ORDER BY id DESC",(session['uid'],))
 rs=rows("SELECT r.*,d.food_name,u.name ngo_name FROM donation_requests r JOIN donations d ON d.id=r.donation_id JOIN users u ON u.id=r.ngo_id WHERE d.restaurant_id=%s ORDER BY r.id DESC",(session['uid'],))
 return page("""<h2>Restaurant dashboard</h2><a class='btn btn-success' href=/donation/new>Add donation</a><h4 class=mt-4>Donations</h4><table class=table><tr><th>Food</th><th>Qty</th><th>Status</th><th>Matching</th></tr>{% for d in ds %}<tr><td>{{d.food_name}}</td><td>{{d.quantity}}</td><td>{{d.status}}</td><td><a href='/matches/{{d.id}}'>View matches</a></td></tr>{% endfor %}</table><h4>Requests</h4><table class=table><tr><th>Food</th><th>NGO</th><th>Score</th><th>Status</th><th></th></tr>{% for r in rs %}<tr><td>{{r.food_name}}</td><td>{{r.ngo_name}}</td><td>{{r.score}}%</td><td>{{r.status}}</td><td>{% if r.status=='pending' %}<form method=post action='/decision/{{r.id}}/approve'><button class='btn btn-sm btn-success'>Approve</button></form><form method=post action='/decision/{{r.id}}/reject'><button class='btn btn-sm btn-danger'>Reject</button></form>{% endif %}</td></tr>{% endfor %}</table>""",ds=ds,rs=rs)
@app.route('/donation/new',methods=['GET','POST'])
@roles('restaurant')
def new_donation():
 if request.method=='POST':
  f=request.form
  try:
   dt=datetime.strptime(f['deadline'],'%Y-%m-%dT%H:%M')
   if dt<=datetime.now(): raise ValueError()
   did=run("INSERT INTO donations(restaurant_id,food_name,category,quantity,location,latitude,longitude,deadline,description) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)",(session['uid'],f['food_name'],f['category'],int(f['quantity']),f['location'],f.get('latitude') or None,f.get('longitude') or None,dt,f.get('description','')))
   return redirect(url_for('matches',did=did))
  except Exception: flash('Check the form and ensure the deadline is in the future.','danger')
 return page("""<div class=formbox><h2>Post food donation</h2><form method=post><label>Food name</label><input class=form-control name=food_name required><label>Category</label><select class=form-select name=category><option>Vegetarian</option><option>Non-vegetarian</option><option>Bakery</option><option>Fruits</option><option>Packaged food</option><option>Other</option></select><label>Quantity (meals)</label><input class=form-control name=quantity type=number min=1 required><label>Pickup location</label><input class=form-control name=location required><label>Pickup deadline</label><input class=form-control name=deadline type=datetime-local required><label>Latitude</label><input class=form-control name=latitude type=number step=any><label>Longitude</label><input class=form-control name=longitude type=number step=any><label>Description</label><textarea class=form-control name=description></textarea><button class='btn btn-success mt-3'>Post donation</button></form></div>""")
@app.route('/matches/<int:did>')
@roles('restaurant')
def matches(did):
 d=row("SELECT * FROM donations WHERE id=%s AND restaurant_id=%s",(did,session['uid']))
 if not d: abort(404)
 ns=rows("SELECT u.name,p.* FROM ngo_profiles p JOIN users u ON u.id=p.user_id WHERE p.available=1")
 out=[]
 for n in ns:
  sc,km=score(d,n); out.append({'name':n['name'],'score':sc,'km':km})
 out.sort(key=lambda x:x['score'],reverse=True)
 return page("""<h2>Smart NGO matching</h2><p>{{d.food_name}} · {{d.quantity}} meals</p><p class='alert alert-info'>Score: 40% distance + 30% category compatibility + 30% NGO capacity. Missing coordinates get a neutral distance score.</p><table class=table><tr><th>NGO</th><th>Distance</th><th>Score</th></tr>{% for n in ns %}<tr><td>{{n.name}}</td><td>{{n.km|round(2) if n.km is not none else 'Not supplied'}}{% if n.km is not none %} km{% endif %}</td><td>{{n.score}}%</td></tr>{% endfor %}</table>""",d=d,ns=out)
@app.route('/ngo')
@roles('ngo')
def ngo():
 ds=rows("SELECT d.*,u.name donor FROM donations d JOIN users u ON u.id=d.restaurant_id WHERE d.status IN ('available','requested') AND d.deadline>NOW()")
 rs=rows("SELECT r.*,d.food_name FROM donation_requests r JOIN donations d ON d.id=r.donation_id WHERE r.ngo_id=%s",(session['uid'],))
 return page("""<h2>NGO dashboard</h2><h4>Available food</h4><div class=row>{% for d in ds %}<div class='col-md-6'><div class=card p-3><h5>{{d.food_name}}</h5><p>{{d.quantity}} meals · {{d.category}}<br>Donor: {{d.donor}}<br>{{d.location}}<br>Pickup by: {{d.deadline}}</p><form method=post action='/request/{{d.id}}'><input class=form-control name=message placeholder='Message (optional)'><button class='btn btn-success mt-2'>Request food</button></form></div></div>{% endfor %}</div><h4 class=mt-4>My requests</h4><table class=table><tr><th>Food</th><th>Status</th></tr>{% for r in rs %}<tr><td>{{r.food_name}}</td><td>{{r.status}}</td></tr>{% endfor %}</table>""",ds=ds,rs=rs)
@app.route('/request/<int:did>',methods=['POST'])
@roles('ngo')
def request_food(did):
 d=row("SELECT * FROM donations WHERE id=%s AND status IN ('available','requested') AND deadline>NOW()",(did,))
 n=row("SELECT * FROM ngo_profiles WHERE user_id=%s",(session['uid'],))
 if not d or not n: flash('Donation unavailable or NGO profile missing.','warning')
 else:
  sc,_=score(d,n)
  try:
   run("INSERT INTO donation_requests(donation_id,ngo_id,message,score) VALUES(%s,%s,%s,%s)",(did,session['uid'],request.form.get('message',''),sc))
   run("UPDATE donations SET status='requested' WHERE id=%s",(did,)); flash('Request submitted.','success')
  except Exception: flash('You may already have requested this donation.','warning')
 return redirect('/ngo')
@app.route('/decision/<int:rid>/<action>',methods=['POST'])
@roles('restaurant')
def decision(rid,action):
 r=row("SELECT r.*,d.restaurant_id FROM donation_requests r JOIN donations d ON d.id=r.donation_id WHERE r.id=%s",(rid,))
 if not r or r['restaurant_id']!=session['uid'] or r['status']!='pending' or action not in ('approve','reject'): abort(404)
 if action=='approve':
  run("UPDATE donation_requests SET status='rejected' WHERE donation_id=%s AND id<>%s AND status='pending'",(r['donation_id'],rid))
  run("UPDATE donation_requests SET status='approved' WHERE id=%s",(rid,))
  run("UPDATE donations SET status='approved' WHERE id=%s",(r['donation_id'],))
 else: run("UPDATE donation_requests SET status='rejected' WHERE id=%s",(rid,))
 return redirect('/restaurant')
@app.route('/volunteer')
@roles('volunteer')
def volunteer():
 av=rows("SELECT r.id rid,d.food_name,d.quantity,d.location,u.name donor,n.name ngo FROM donation_requests r JOIN donations d ON d.id=r.donation_id JOIN users u ON u.id=d.restaurant_id JOIN users n ON n.id=r.ngo_id LEFT JOIN deliveries x ON x.request_id=r.id WHERE r.status='approved' AND x.id IS NULL")
 mine=rows("SELECT x.*,d.food_name,d.location FROM deliveries x JOIN donation_requests r ON r.id=x.request_id JOIN donations d ON d.id=r.donation_id WHERE x.volunteer_id=%s",(session['uid'],))
 return page("""<h2>Volunteer dashboard</h2><h4>Approved assignments</h4><table class=table><tr><th>Food</th><th>Donor</th><th>NGO</th><th>Location</th><th></th></tr>{% for d in av %}<tr><td>{{d.food_name}}</td><td>{{d.donor}}</td><td>{{d.ngo}}</td><td>{{d.location}}</td><td><form method=post action='/accept/{{d.rid}}'><button class='btn btn-success btn-sm'>Accept</button></form></td></tr>{% endfor %}</table><h4>My deliveries</h4><table class=table><tr><th>ID</th><th>Food</th><th>Status</th><th>Action</th></tr>{% for d in mine %}<tr><td>{{d.id}}</td><td>{{d.food_name}}</td><td>{{d.status}}</td><td>{% if d.status=='assigned' %}<a class='btn btn-sm btn-outline-success' href='/qr/{{d.id}}'>Show QR</a>{% elif d.status=='picked_up' %}<form method=post action='/complete/{{d.id}}'><button class='btn btn-success btn-sm'>Mark delivered</button></form>{% endif %}</td></tr>{% endfor %}</table><a href=/scan>Verify pickup with scanned token</a>""",av=av,mine=mine)
@app.route('/accept/<int:rid>',methods=['POST'])
@roles('volunteer')
def accept(rid):
 r=row("SELECT * FROM donation_requests WHERE id=%s AND status='approved'",(rid,))
 if r:
  t=secrets.token_urlsafe(32)
  try:
   did=run("INSERT INTO deliveries(request_id,volunteer_id,token,status) VALUES(%s,%s,%s,'assigned')",(rid,session['uid'],t))
   os.makedirs('static/qr_codes',exist_ok=True); qrcode.make(t).save(f'static/qr_codes/delivery_{did}.png')
   flash('Delivery accepted and QR code generated.','success')
  except Exception: flash('Another volunteer may have accepted this assignment.','warning')
 return redirect('/volunteer')
@app.route('/qr/<int:did>')
@roles('volunteer','admin')
def qr(did):
 d=row("SELECT * FROM deliveries WHERE id=%s",(did,))
 if not d or (session['role']!='admin' and d['volunteer_id']!=session['uid']): abort(404)
 return page("<div class=formbox text-center><h2>Pickup QR</h2><img class='img-fluid qr' src='/static/qr_codes/delivery_{{d.id}}.png'><p>Scan this code with a QR reader, then paste the token on the verification page.</p><a href=/scan>Verify pickup</a></div>",d=d)
@app.route('/scan',methods=['GET','POST'])
@roles('volunteer')
def scan():
 if request.method=='POST':
  d=row("SELECT * FROM deliveries WHERE token=%s",(request.form.get('token',''),))
  if not d or d['volunteer_id']!=session['uid']: flash('Invalid token or wrong volunteer.','danger')
  elif d['status']!='assigned': flash('Pickup already verified or delivery closed.','warning')
  else: run("UPDATE deliveries SET status='picked_up',picked_at=NOW() WHERE id=%s AND status='assigned'",(d['id'],)); flash('Pickup verified!','success')
  return redirect('/volunteer')
 return page("<div class=formbox><h2>Verify pickup</h2><p>Scan QR using a QR reader and paste its token below.</p><form method=post><label>QR token</label><input class=form-control name=token required><button class='btn btn-success mt-3'>Verify</button></form></div>")
@app.route('/complete/<int:did>',methods=['POST'])
@roles('volunteer')
def complete(did):
 d=row("SELECT * FROM deliveries WHERE id=%s AND volunteer_id=%s",(did,session['uid']))
 if d and d['status']=='picked_up':
  run("UPDATE deliveries SET status='delivered',delivered_at=NOW() WHERE id=%s",(did,))
  run("UPDATE donations SET status='completed' WHERE id=(SELECT donation_id FROM donation_requests WHERE id=%s)",(d['request_id'],))
 else: flash('Verify pickup first.','warning')
 return redirect('/volunteer')
@app.route('/admin')
@roles('admin')
def admin():
 s=row("SELECT (SELECT COUNT(*) FROM users) users,(SELECT COUNT(*) FROM donations) donations,(SELECT COUNT(*) FROM users WHERE role='ngo') ngos,(SELECT COUNT(*) FROM deliveries WHERE status='delivered') delivered,(SELECT COALESCE(SUM(quantity),0) FROM donations WHERE status='completed') meals")
 return page("<h2>Admin dashboard</h2><div class=row>{% for k,v in s.items() %}<div class='col-md-4 stat'><h3>{{v}}</h3>{{k}}</div>{% endfor %}</div>",s=s)
@app.errorhandler(403)
def forbidden(e): return page("<h1>403</h1><p>Access denied.</p>"),403
@app.errorhandler(404)
def missing(e): return page("<h1>404</h1><p>Record not found.</p>"),404
if __name__=='__main__': app.run(debug=True)
