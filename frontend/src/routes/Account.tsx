/** AppRoutes içeriğini oturuma göre açar. API her korumalı istekte çerezi ayrıca denetler. */
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { post, request } from "../api";

const User = createContext("");
type Session = {email:string|null};
// BÖLÜM | OTURUM KONTROLÜ
// Gate, /auth/session üzerinden oturumu kontrol eder.
// Geçerli oturum varsa uygulamayı, yoksa giriş formunu açar.
export function Gate({children}:{children:ReactNode}){
  const [email,setEmail]=useState<string|null>();
  const [register,setRegister]=useState(false);
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  // undefined ilk sorguyu, null ise sorgu sonunda oturumsuz kullanıcıyı temsil eder.
  useEffect(() => {
    request<Session>("/auth/session")
      .then(session => setEmail(session.email))
      .catch(() => {
        setEmail(null);
        setError("Sunucuya bağlanılamadı.");
      });
  }, []);

  // BÖLÜM | KULLANICI GİRİŞİ VE KAYIT
  // Giriş veya kayıt için sunucuya e-posta ve parolayı gönderir. accounts.py içindeki enter
  // başarılı olursa oturum açılır.
  async function enter(credentials: unknown) {
    setBusy(true);
    setError("");
    try {
      const endpoint = register ? "/auth/register" : "/auth/login";
      const session = await post<Session>(endpoint, credentials);
      setEmail(session.email);
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if(email===undefined)return <main>Oturum kontrol ediliyor…</main>;
  if(email)return <User.Provider value={email}>{children}</User.Provider>;
  return <main className="gate"><div className="login-box">
    <div className="intro"><strong>Satış Tahmini</strong><h1>Satışların nasıl değişecek?</h1>
    <p>Kendi verinle çalış veya bir senaryo oluşturup tahmin modellerini karşılaştır.</p>
    <svg viewBox="0 0 320 120" aria-hidden="true">{[28,40,35,56,45,58,77,68,93,84,101,114].map((v,i)=><rect key={i} x={i*27} y={120-v} width="18" height={v} rx="4" fill={i<8?"#679de7":"#68e2c1"}/>)}</svg></div>
    <div className="panel"><h2>{register?"Hesap oluştur":"Giriş yap"}</h2>
    <form onSubmit={e=>{e.preventDefault();void enter(Object.fromEntries(new FormData(e.currentTarget)))}}>
      <label>E-posta<input type="email" name="email" required maxLength={160} autoComplete="email"/></label>
      <label>Parola<input type="password" name="password" placeholder="En az 8 karakter" minLength={8} maxLength={128} required autoComplete={register?"new-password":"current-password"}/></label>
      {error&&<span role="alert">{error}</span>}
      <button disabled={busy}>{register?"Kayıt ol":"Giriş yap"}</button>
    </form>
    <button className="plain" disabled={busy} onClick={()=>{setRegister(!register);setError("")}}>{register?"Hesabım var, giriş yap":"Yeni hesap oluştur"}</button>
    {!register&&<><h3>Örnek hesapla dene</h3>{["analist","planlama"].map(name=><button className="sample" disabled={busy} key={name} onClick={()=>enter({email:name+"@example.com",password:"Demo2026!"})}>{name}@example.com →</button>)}</>}
    <small>Veri setlerin, modellerin ve tahminlerin hesabına özeldir. Örnek hesapları herkes kullanabilir.</small></div>
  </div></main>
}

export function Account() {
  const email = useContext(User);
  // BÖLÜM | OTURUMU KAPATMA
  // Sunucudan oturumu silmesini ister.
  // İşlem başarılıysa ana sayfayı yeniden açarak oturum kontrolünü tekrar çalıştırır.
  async function logout() {
    try {
      await post("/auth/logout", {});
      location.assign("/");
    } catch {
      alert("Çıkış yapılamadı.");
    }
  }

  return <button className="plain" onClick={logout}>{email} · Çıkış yap</button>
}
