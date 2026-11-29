import { useEffect, useState } from 'react';
import { ArrowRight, Check, ChevronDown, Clock3, Home, Menu, Search, ShieldCheck, Sparkles, X } from 'lucide-react';

const API='/api';
async function request(path, options={}) {
  const res=await fetch(API+path,{credentials:'include',...options,headers:{'Content-Type':'application/json',...(options.headers||{})}});
  if(res.status===204) return null;
  const body=await res.json().catch(()=>({}));
  if(!res.ok) throw new Error(body.detail||'Something went wrong. Please try again.');
  return body;
}
const services=['Plumber','Electrician','Carpenter','Painter','Cleaning','AC Repair','Mason','Gardener'];
const icons=['🔧','⚡','🪚','🖌️','✨','❄️','🧱','🌿'];

export default function App(){
  const [user,setUser]=useState(null),[csrf,setCsrf]=useState(''),[workers,setWorkers]=useState([]),[service,setService]=useState(''),[city,setCity]=useState(''),[modal,setModal]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState(false),[menu,setMenu]=useState(false);
  async function loadWorkers(){try{setWorkers(await request(`/workers${service||city?`?${new URLSearchParams({...service&&{service},...city&&{city}})}`:''}`));}catch(e){setNotice(e.message)}}
  async function load(){try{const c=await request('/auth/csrf');setCsrf(c.csrf_token);try{setUser(await request('/auth/me'))}catch{} }catch{} try{setWorkers(await request('/workers'))}catch{}}
  useEffect(()=>{load()},[]); useEffect(()=>{if(csrf)loadWorkers()},[service,city,csrf]);
  async function submitAuth(e){e.preventDefault();setBusy(true);setNotice('');const form=new FormData(e.currentTarget),isRegister=modal==='register';const payload={email:form.get('email'),password:form.get('password')};if(isRegister)Object.assign(payload,{name:form.get('name'),role:form.get('role'),city:form.get('city'),phone:form.get('phone')||null,address:form.get('address')||null,...form.get('role')==='worker'?{service:form.get('service'),experience:form.get('experience'),hourly_rate:Number(form.get('rate')),about:form.get('about')||''}:{}});try{const result=await request(`/auth/${isRegister?'register':'login'}`,{method:'POST',headers:{'X-CSRF-Token':csrf},body:JSON.stringify(payload)});setUser(result.user);setCsrf(result.csrf_token);setModal('');setNotice(isRegister&&result.user.role==='worker'?'Account created. Your worker profile is pending admin approval.':'Welcome back!')}catch(err){setNotice(err.message)}finally{setBusy(false)}}
  async function logout(){try{await request('/auth/logout',{method:'POST',headers:{'X-CSRF-Token':csrf}})}catch{}setUser(null);setNotice('You are signed out.')}
  async function book(worker){if(!user){window.location.assign('/login');return}if(user.role!=='user'){setNotice('Sign in with a customer account to book a service.');return}const date=new Date(Date.now()+86400000).toISOString().slice(0,10);const address=prompt('Service address?');if(!address)return;try{await request('/bookings',{method:'POST',headers:{'X-CSRF-Token':csrf},body:JSON.stringify({worker_id:worker.id,scheduled_date:date,scheduled_time:'10:00',address,problem:'Home service request'})});setNotice(`Booking request sent to ${worker.name}.`)}catch(e){setNotice(e.message)}}
  return <><header className="nav"><a className="brand" href="#top"><span className="brand-icon"><Home size={19}/></span> servenest<span className="brand-dot">.</span></a><nav className={menu?'open':''}><a href="#services">Services</a><a href="#how">How it works</a><a href="#pros">Find a pro</a></nav><div className="nav-actions">{user?<><span className="user-name">Hi, {user.name.split(' ')[0]}</span><button className="text-button" onClick={logout}>Sign out</button></>:<><a className="text-button" href="/login">Log in</a><a className="button small" href="/login?mode=register">Get started <ArrowRight size={15}/></a></>}<button className="menu-button" onClick={()=>setMenu(!menu)} aria-label="Toggle menu">{menu?<X/>:<Menu/>}</button></div></header>
  <main id="top"><section className="hero"><div className="hero-copy"><div className="eyebrow"><Sparkles size={14}/> YOUR HOME, IN GOOD HANDS</div><h1>Home, <span>handled.</span></h1><p className="hero-lede">The good feeling of finding someone you can count on. Discover skilled local pros for all the little things that make a house a home.</p><div className="search-box"><div><label>WHAT DO YOU NEED?</label><select value={service} onChange={e=>setService(e.target.value)}><option value="">Choose a service</option>{services.map(s=><option key={s}>{s}</option>)}</select></div><i/><div><label>YOUR CITY</label><input value={city} onChange={e=>setCity(e.target.value)} placeholder="e.g. Bengaluru"/></div><button className="search-button" onClick={()=>document.getElementById('pros').scrollIntoView({behavior:'smooth'})}><Search size={19}/></button></div><div className="trust-line"><ShieldCheck size={16}/> Every professional reviewed before joining <span>·</span> No hidden fees</div></div><div className="hero-art"><div className="sun"/><div className="art-card art-card-top"><span className="avatar">👩🏽‍🔧</span><div><b>Good work, good people.</b><small>Local professionals, made easy</small></div><div className="rating">★★★★★ <small>4.9</small></div></div><div className="house-illustration"><div className="roof"/><div className="house"><div className="window w1"/><div className="window w2"/><div className="door"/><div className="plant p1">🌿</div><div className="plant p2">🪴</div></div><div className="ground"/></div><div className="art-card art-card-bottom"><span className="check"><Check size={15}/></span><div><b>A little help, right on time.</b><small>Book someone brilliant today</small></div></div></div></section>
  <section className="proof"><div><strong>Local talent</strong><span>Right around the corner</span></div><div><strong>People first</strong><span>Good work starts with trust</span></div><div><strong>Clear from the start</strong><span>Know what to expect</span></div></section>
  <section id="services" className="section services"><div className="section-head"><div><div className="eyebrow">THE EVERYDAY, MADE EASIER</div><h2>What can we help with?</h2></div><p>From the quick fixes to the long overdue, there’s a pro for that.</p></div><div className="service-grid">{services.map((s,i)=><button key={s} className={`service-tile ${service===s?'selected':''}`} onClick={()=>{setService(service===s?'':s);document.getElementById('pros').scrollIntoView({behavior:'smooth'})}}><span>{icons[i]}</span><b>{s}</b><ArrowRight size={16}/></button>)}</div></section>
  <section className="how" id="how"><div className="how-inner"><div className="eyebrow">A BETTER WAY TO GET IT DONE</div><h2>Easy as one, two, <span>done.</span></h2><div className="steps"><div><label>01</label><h3>Tell us what you need</h3><p>Pick a service and find people who know their stuff.</p></div><div><label>02</label><h3>Meet your kind of pro</h3><p>Explore profiles and choose someone who feels right.</p></div><div><label>03</label><h3>Put your feet up</h3><p>They handle the hard part. You enjoy the home part.</p></div></div></div></section>
  <section id="pros" className="section pros"><div className="section-head"><div><div className="eyebrow">GOOD PEOPLE, GOOD WORK</div><h2>{service?`${service} professionals`:'Meet your local pros'}</h2></div><div className="filter"><select aria-label="Filter by service" value={service} onChange={e=>setService(e.target.value)}><option value="">All services</option>{services.map(s=><option key={s}>{s}</option>)}</select><ChevronDown size={15}/></div></div>{workers.length?<div className="pro-grid">{workers.map((w,i)=><article className="pro-card" key={w.id}><div className="pro-cover" style={{'--hue':(i*43+165)%360}}><span className="pro-avatar">{['👨🏽‍🔧','👩🏽‍🎨','👨🏽‍💻','👩🏾‍🔧'][i%4]}</span>{w.available&&<span className="available"><i/> Available</span>}</div><div className="pro-info"><div className="pro-title"><h3>{w.name}</h3><span>★ {w.rating?.toFixed(1)||'New'}</span></div><p>{w.service} <span>·</span> {w.city}</p><div className="pro-meta"><span><Clock3 size={14}/> {w.experience} experience</span><b>₹{Number(w.hourly_rate).toLocaleString('en-IN')}<small>/hr</small></b></div><button className="outline-button" disabled={!w.available} onClick={()=>book(w)}>{w.available?'View profile & book':'Currently unavailable'} <ArrowRight size={15}/></button></div></article>)}</div>:<div className="empty"><span>🔎</span><h3>{service||city?'No pros found for those filters':'Your neighborhood pros are joining us'}</h3><p>{service||city?'Try another service or city.':'Check back soon — we’re growing our local community.'}</p>{(service||city)&&<button className="text-button" onClick={()=>{setService('');setCity('')}}>Clear filters</button>}</div>}</section>
  <section className="cta"><div><span className="eyebrow">SKILLED AT WHAT YOU DO?</span><h2>Good at your work?<br/>There’s a place for you here.</h2><p>Meet great customers and grow a business that feels like yours.</p><a className="button light" href="/worker-login?mode=register">Join as a professional <ArrowRight size={16}/></a></div><div className="cta-emoji">🧰</div></section></main>
  <footer><a className="brand" href="#top"><span className="brand-icon"><Home size={19}/></span> servenest<span className="brand-dot">.</span></a><span>A little help makes a house a home.</span><small>© {new Date().getFullYear()} ServeNest</small></footer>
  {notice&&<div className="toast" role="status">{notice}<button onClick={()=>setNotice('')} aria-label="Dismiss"><X size={16}/></button></div>}
  {modal&&<div className="modal-backdrop" onClick={()=>setModal('')}><div className="modal" onClick={e=>e.stopPropagation()}><button className="modal-close" onClick={()=>setModal('')} aria-label="Close"><X/></button><div className="eyebrow">{modal==='login'?'WELCOME BACK':'COME ON IN'}</div><h2>{modal==='login'?'Good to see you.':'Let’s get started.'}</h2><p>{modal==='login'?'Sign in to pick up where you left off.':'Join the neighborhood that gets things done.'}</p><form onSubmit={submitAuth}>{modal==='register'&&<><input name="name" placeholder="Your name" minLength="2" required/><input name="city" placeholder="City" required/><input name="phone" placeholder="Phone (optional)"/><select name="role"><option value="user">I need home services</option><option value="worker">I offer home services</option></select><div className="worker-fields"><select name="service">{services.map(s=><option key={s}>{s}</option>)}</select><input name="experience" placeholder="Experience (e.g. 5 years)"/><input type="number" name="rate" min="1" placeholder="Hourly rate in ₹"/><textarea name="about" placeholder="A little about your work"/></div></>}<input type="email" name="email" placeholder="Email address" required/><input type="password" name="password" placeholder="Password (12+ characters)" minLength={modal==='register'?12:1} required/><button className="button full" disabled={busy}>{busy?'Please wait…':modal==='login'?'Sign in':'Create account'} <ArrowRight size={16}/></button></form><div className="switch-auth">{modal==='login'?<>New here? <button onClick={()=>setModal('register')}>Create an account</button></>:<>Already a member? <button onClick={()=>setModal('login')}>Sign in</button></>}</div></div></div>}</>;
}

export function AuthPage({role}){
  const worker=role==='worker';
  const [mode,setMode]=useState(new URLSearchParams(window.location.search).get('mode')==='register'?'register':'login');
  const [csrf,setCsrf]=useState('');
  const [message,setMessage]=useState('');
  const [error,setError]=useState('');
  const [busy,setBusy]=useState(false);
  useEffect(()=>{request('/auth/csrf').then(data=>setCsrf(data.csrf_token)).catch(e=>setError(e.message))},[]);
  async function submit(e){
    e.preventDefault(); setBusy(true); setError(''); setMessage('');
    const data=new FormData(e.currentTarget);
    const payload={email:data.get('email'),password:data.get('password')};
    if(mode==='register'){
      Object.assign(payload,{name:data.get('name'),role,city:data.get('city'),phone:data.get('phone')||null,address:worker?null:(data.get('address')||null)});
      if(worker)Object.assign(payload,{service:data.get('service'),experience:data.get('experience'),hourly_rate:Number(data.get('rate')),about:data.get('about')||''});
    }
    try{
      const result=await request(`/auth/${mode==='register'?'register':'login'}`,{method:'POST',headers:{'X-CSRF-Token':csrf},body:JSON.stringify(payload)});
      setCsrf(result.csrf_token);
      if(mode==='login'&&(worker?result.user.role!=='worker':!['user','admin'].includes(result.user.role))){
        await request('/auth/logout',{method:'POST',headers:{'X-CSRF-Token':result.csrf_token}});
        throw new Error(`This account is for ${result.user.role==='worker'?'professionals':'customers'}. Use the ${result.user.role==='worker'?'professional':'customer'} sign-in page.`);
      }
      if(mode==='register'){
        setMessage(worker?'Your professional account is created and awaiting admin approval.':'Your customer account is ready. You can now sign in.');
        setMode('login');
        return;
      }
      window.location.assign('/');
    }catch(e){setError(e.message)}finally{setBusy(false)}
  }
  return <div className="auth-page">
    <header className="auth-top"><a className="brand" href="/"><span className="brand-icon"><Home size={19}/></span> servenest<span className="brand-dot">.</span></a><a className="auth-home" href="/">Back to home</a></header>
    <main className="auth-layout">
      <section className={`auth-story ${worker?'worker-story':''}`}><div className="eyebrow">{worker?'FOR SKILLED PROFESSIONALS':'A LITTLE HELP, RIGHT AT HOME'}</div><h1>{worker?<>Good work<br/>deserves <span>good people.</span></>:<>Home feels better<br/>when it’s <span>handled.</span></>}</h1><p>{worker?'Grow your local business, meet great customers, and make your skills easier to find.':'Find reliable local professionals and make your next home project feel simple.'}</p><div className="auth-benefit"><ShieldCheck size={18}/><span>{worker?'Your profile is reviewed before it appears publicly.':'Your account keeps bookings and requests in one place.'}</span></div><div className="auth-story-art">{worker?'🧰':'🏡'}</div></section>
      <section className="auth-card"><div className="eyebrow">{worker?'PROFESSIONAL PORTAL':'CUSTOMER PORTAL'}</div><h2>{mode==='login'?'Welcome back':worker?'Join as a professional':'Create your account'}</h2><p className="auth-intro">{mode==='login'?'Sign in to continue to ServeNest.':worker?'Tell us about your skills so nearby customers can find you.':'A few details and you’re ready to get started.'}</p>
        {message&&<div className="auth-success" role="status">{message}</div>}{error&&<div className="auth-error" role="alert">{error}</div>}
        <form onSubmit={submit} className="auth-form">
          {mode==='register'&&<><label>Your name<input name="name" autoComplete="name" minLength="2" required placeholder="Full name"/></label><label>City<input name="city" autoComplete="address-level2" required placeholder="e.g. Bengaluru"/></label><label>Phone <span className="optional">Optional</span><input name="phone" autoComplete="tel" placeholder="Phone number"/></label>
            {worker?<div className="worker-fields auth-worker-fields"><label>Service<select name="service">{services.map(s=><option key={s}>{s}</option>)}</select></label><label>Experience<input name="experience" required maxLength="32" placeholder="e.g. 5 years"/></label><label>Hourly rate (₹)<input type="number" name="rate" min="1" required placeholder="e.g. 500"/></label><label>About your work<textarea name="about" maxLength="600" placeholder="Describe the work you do"/></label></div>:<label>Home address <span className="optional">Optional</span><input name="address" autoComplete="street-address" placeholder="Street and area"/></label>}
          </>}
          <label>Email address<input type="email" name="email" autoComplete="email" required placeholder="you@example.com"/></label>
          <label>Password<input type="password" name="password" autoComplete={mode==='login'?'current-password':'new-password'} minLength={mode==='register'?12:1} required placeholder={mode==='register'?'At least 12 characters':'Your password'}/></label>
          <button className="button full" disabled={busy||!csrf}>{busy?'Please wait…':mode==='login'?'Sign in':'Create account'} <ArrowRight size={16}/></button>
        </form>
        <div className="auth-switch">{mode==='login'?<>New to ServeNest? <button onClick={()=>{setMode('register');setMessage('');setError('')}}>Create an account</button></>:<>Already have an account? <button onClick={()=>{setMode('login');setMessage('');setError('')}}>Sign in</button></>}</div>
        <div className="auth-other">{worker?<>Looking for home services? <a href="/login">Customer sign in</a></>:<>Are you a home service professional? <a href="/worker-login">Professional sign in</a></>}</div>
      </section>
    </main>
    <footer className="auth-footer">© {new Date().getFullYear()} ServeNest <span>·</span> Home, handled.</footer>
  </div>;
}
