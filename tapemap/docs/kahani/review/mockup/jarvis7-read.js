/* jarvis7-read.js: what the marked chart (jarvis7.html) reads out of ONE Jarvis frame. Pure: no page, no network, no clock.
     dayOf(frame, extra)  the frame GET /api/jarvis serves (or a saved jarvis6-day file) -> one minute grid from 09:15, holes kept
     boot(day)            the word per minute, the marks, the story's chapters, the walls: rebuilt with every new frame
     model(day, st, box)  everything the page draws at one minute st.m (st.f < 1 = that minute is still forming)
   Causal: a value at minute m uses minutes <= m only, and a fact is drawn from the minute it was KNOWN (test_jarvis7.py scrambles
   the rest of the day and asks for the same screen). Every threshold here is [I], a first guess from 25 Nov 2026; nothing here is
   a registered rule, a rate or an order. The plan's word on a signal is execute.py's, never this file's. */
(function (root) {
"use strict";
const R=x=>x.toFixed(1),nf=(x,p=0)=>x==null?'–':Math.abs(x).toFixed(p).replace(/\B(?=(\d{3})+(?!\d))/g,','),f0=x=>nf(x,x==null||Math.abs(x-Math.round(x))<1e-6?0:Math.abs(x*10-Math.round(x*10))<1e-5||Math.abs(x*100-Math.round(x*100))>1e-5?1:2);   // a level keeps every digit it has (23,070.25); a worked-out one gets one
const sn=(x,p=0)=>{const r=+Number(x).toFixed(p);return r===0?'0':(r>0?'+':'−')+nf(r,p)},cap1=t=>t?t[0].toUpperCase()+t.slice(1):'';
const T=m=>{const t=555+m;return String(t/60|0).padStart(2,'0')+':'+String(t%60).padStart(2,'0')};
const M=t=>+t.slice(0,2)*60+ +t.slice(3,5)-555;
const med=a=>{if(!a.length)return 0;const b=[...a].sort((x,y)=>x-y);return b[b.length>>1]};
const sum=(a,i,j)=>{let s=0;for(let k=Math.max(0,i);k<=j;k++)s+=a[k]||0;return s};
const CU='#0f9d76',CD='#e5484d',INK='#15181e',MUT='#6b7280',ORB='#d97757',ORT='#a8492b',GR='#8a8f99',UPT='#0b7a5b',DNT='#c02a35';
const LT=n=>`${nf(n)} lot${nf(n)==='1'?'':'s'}`;
const pc=v=>sn(v,1)==='0'?'0.0%':`${v>0?'+':'−'}${Math.abs(v).toFixed(1)}%`;
const LAST=384,CHAIN=375,FLAT=15*60-555;                        // 15:39 (futures), 15:30 (the chain and the index end), and the plan's flat-by minute (15:00)
// a price that stops moving in the closing auction (15:15 on) is a stopped index, not a quiet one
const stopped=(a,m)=>{if(m<=355||a[m]==null)return null;let j=m;while(j>0&&a[j-1]===a[m])j--;return m-j>=2?j:null};
const wrap=(t,w)=>{let n=1,x=0;for(const q of t.split(' ')){const l=q.length*6.9;if(l>w)return 9;if(x&&x+3.5+l>w){n++;x=l}else x+=(x?3.5:0)+l}return n};
// what counts as big. NIFTY's numbers are lots and lakh read off 25 Nov; the others have no sizes of their own yet, so only "times normal" speaks there
const SIZES={NIFTY:{hit:1000,big:3000,run:600,bm:300,oi:8,oi0:40,q:60,q1:20,q5:50,foi:500,lv:500}};
const SMALL={hit:Infinity,big:Infinity,run:0,bm:0,oi:0,oi0:Infinity,q:1,q1:1,q5:1,foi:Infinity};

/* ------------------------------------------------------------ one frame -> one day on a minute grid -- */
const words=w=>String(w||'').replace(/✗|✓/g,'').trim();
// the plan's reason in plain words (execute.py: TREND, F15, LEG, shallow, stops today, the 2R hold)
function whyOf(w){const s=words(w),o=[];let g;if(/TREND/.test(s))o.push('VWAP not touched for 2 hours');if(/F15/.test(s))o.push('price held beyond the first 15 minutes');if(/LEG/.test(s))o.push('the other side already paid 2R today');if((g=/(\d+) stops today/.exec(s)))o.push(`${g[1]} stops today`);if((g=/you are \+([\d.]+)R/.exec(s)))o.push(`the open trade was ${g[1]}R up`);if(!o.length&&(g=/shallow ([\d.]+)/.exec(s)))o.push(`shallow, ${g[1]} bands out`);return o.join(', ')}
const LOTS={A:5,B:3,S:3};
function sigOf(D,x){                                            // one signal of the plan, with what the candles did to its stop
  const s=x.side==='SELL'?-1:1,k=x.m+2;let xm=Infinity;for(let j=k+1;j<D.c.length&&j<=FLAT;j++)if(!D.hole[j]&&(s<0?D.h[j]>x.stop:D.l[j]<x.stop)){xm=j;break}
  return {id:'S'+x.m,t:'S',m:x.m,k,s,side:x.side,px:x.px,stop:x.stop,word:x.word||null,grade:x.grade||null,lots:x.grade?LOTS[x.grade]:null,why:whyOf(x.why),raw:x.why||'',label:x.label||'',checks:x.checks||[],card:x.card||null,xm,end:x.end||null,vw:x.vw??null,ends:x.ends||null,at:x.at??null,late:x.at!=null?x.at-(k+1)>5:D.startM!=null&&k<D.startM,xa:(()=>{for(let j=k;j>=0;j--)if((s<0?D.h[j]:D.l[j])===x.stop)return Math.floor(j/3)*3;return null})()}}
function dayOf(fr,extra){
  if(!fr||(fr.ok===false&&!fr.mins&&!fr.o))return null;
  const page=!fr.mins,mins=page?fr.o.map((_,i)=>T(i)):fr.mins,at=mins.map(M),n=Math.min(LAST,Math.max(...at.filter(i=>i>=0)))+1;
  if(!(n>0))return null;
  const grid=a=>{const o=Array(n).fill(null);if(a)at.forEach((i,j)=>{if(i>=0&&i<n&&a[j]!=null)o[i]=a[j]});return o},idx=fr.idx||'NIFTY',step=fr.step||50;
  const D={idx,day:fr.day,step,lot:fr.lot||null,fl:SIZES[idx]||SMALL,live:!!fr.live,page,x:extra||{}};
  const P=page?{o:fr.o,h:fr.h,l:fr.l,c:fr.c,d:fr.delta}:{o:fr.fo||fr.fut,h:fr.fhi,l:fr.flo,c:fr.fut,d:(fr.flow||[]).some(v=>v!=null)?fr.flow:fr.delta};
  const fs=page?[]:fr.flow_src||[];D.fs=grid(fs);D.flowOf=idx!=='NIFTY'&&(fs.includes('N')||idx==='SENSEX'&&!(fr.delta||[]).some(v=>v!=null))?'NIFTY':null;D.fw=D.flowOf?'NIFTY ':'';
  D.o=grid(P.o);D.h=grid(P.h);D.l=grid(P.l);D.c=grid(P.c);D.s=grid(fr.spot);D.dr=grid(P.d);D.vw=grid(fr.vwap);D.sd=grid(fr.sd);D.oi=grid(fr.oi);
  // a minute with no candle is a hole: it is drawn empty, its flat stand-in only keeps the sums from breaking
  D.hole=D.c.map(v=>v==null);const f1=D.c.findIndex(v=>v!=null);if(f1<0)return null;
  let pv=D.o[f1]??D.c[f1],bs=0,sv=null,vv=D.vw.find(v=>v!=null)??pv,dv=0,ov=null;
  for(let i=0;i<n;i++){if(D.hole[i]){D.o[i]=D.h[i]=D.l[i]=D.c[i]=pv}else{D.o[i]=D.o[i]??pv;D.h[i]=Math.max(D.h[i]??D.c[i],D.o[i],D.c[i]);D.l[i]=Math.min(D.l[i]??D.c[i],D.o[i],D.c[i])}pv=D.c[i];
    if(D.s[i]==null)D.s[i]=sv==null?D.c[i]-bs:D.c[i]-bs;else bs=D.c[i]-D.s[i];sv=D.s[i];vv=D.vw[i]=D.vw[i]??vv;dv=D.sd[i]=D.sd[i]??dv;ov=D.oi[i]=D.oi[i]??ov}
  const b3=(fr.exec||{}).b3||(page?fr.b3:null)||[],vol=grid(fr.vol),st=(rows,w)=>{const v=Array(n).fill(null),s=Array(n).fill(null);let j=0,a=null;for(let i=0;i<n;i++){while(j<rows.length&&rows[j][0]+2<=i)a=rows[j++];if(a){v[i]=a[1];s[i]=a[2]}}D.vw=v;D.sd=s;D.bands=w};
  if(b3.length)st(b3.map(x=>[page?x[0]:M(x[0]),x[1],x[2]]).filter(x=>x[2]!=null),'3-minute');
  else if(vol.some(v=>v>0)){const o=[];let q=0,pv3=0,s2=0;for(let a=0;a+2<n;a+=3){const v=(vol[a]||0)+(vol[a+1]||0)+(vol[a+2]||0);if(!v||D.hole[a+2])continue;const p=(Math.max(D.h[a],D.h[a+1],D.h[a+2])+Math.min(D.l[a],D.l[a+1],D.l[a+2])+D.c[a+2])/3;q+=v;pv3+=p*v;const w=pv3/q;s2+=v*(p-w)**2;o.push([a,w,Math.sqrt(s2/q)])}st(o,'3-minute')}   // contract_bars._Vwap's own running sum
  else D.bands='1-minute';
  D.d=D.dr.map(v=>v||0);D.gap=(a,b)=>{let k=0;for(let i=Math.max(0,a);i<=b;i++)if(D.dr[i]==null)k++;return k};D.rows=grid(fr.spot);D.noSpot=!(fr.spot||[]).some(v=>v!=null);
  // the other two indices, whichever this page is on
  const three={NIFTY:grid(fr.nf),BANKNIFTY:grid(fr.bnf),SENSEX:grid(fr.sx)};D.pn=['BANKNIFTY','SENSEX','NIFTY'].filter(k=>k!==idx).slice(0,2);[D.bn,D.sx]=D.pn.map(k=>three[k]);D.setPrev=p=>{D.pc=D.pn.map((k,i)=>{const v=(p||{})[k],a=[D.bn,D.sx][i].find(x=>x!=null);return v&&a&&Math.abs(a/v-1)<.1?v:null})};D.setPrev(D.x.prev);  // a close 10% away is another contract's or a bad read: no change is shown

  // option OI: every strike as read (null = not read), and a carried copy for drawing
  const raw={ce:{},pe:{}},ks=new Set();
  if(page)for(const s of ['ce','pe'])for(const k in (fr.chain||{})[s]||{}){raw[s][+k]=grid(fr.chain[s][k]);ks.add(+k)}
  else for(const t in fr.ladder||{}){const i=M(t);if(i<0||i>=n)continue;for(const s of ['ce','pe'])for(const k in fr.ladder[t][s]||{}){const v=fr.ladder[t][s][k];if(v==null)continue;(raw[s][+k]=raw[s][+k]||Array(n).fill(null))[i]=v;ks.add(+k)}}
  const mid=D.c[n-1],KS=[...ks].sort((a,b)=>a-b).filter(k=>raw.ce[k]&&raw.pe[k]);D.KS=KS;D.raw=raw;
  D.ks=KS.filter(k=>k>=Math.min(...D.l)-10*step&&k<=Math.max(...D.h)+10*step);const carry=a=>{let v=null;return a.map(x=>v=x??v)};D.ce=D.ks.map(k=>carry(raw.ce[k]));D.pe=D.ks.map(k=>carry(raw.pe[k]));
  D.seen=Array(n).fill(false);for(let i=0;i<n;i++)D.seen[i]=KS.some(k=>raw.ce[k][i]!=null);D.rd=[];for(let i=0,l=-1;i<n;i++){if(D.seen[i])l=i;D.rd.push(l)}D.i0=D.seen.indexOf(true);D.noCh=m=>m>=CHAIN?'chain ended':D.i0<0||m<D.i0?'no chain yet':'no chain';D.noChL=m=>m>=CHAIN?'The option chain ends at 15:30.':D.rd[m]<0?'No option chain has been read yet.':`No option chain at this minute, the last read was ${T(D.rd[m])}.`;
  chainReads(D);fights5(D);
  // pushes: [push minute, answer known, way, lots, strike, side, answer, change over the strike and two either side, who]
  // the change in OI is the push's own (chg; `via` band = that strike and two on each side). A saved page has none: the strike alone, then the band, whichever agrees with the answer
  const band=(s,k,a,b)=>{let t=0,q=0;for(const j of [-2,-1,0,1,2]){const z=raw[s][k+j*step];if(z&&z[a]!=null&&z[b]!=null){t+=z[b]-z[a];q++}}return q>=3?Math.round(t*10)/10:null},own=(s,k,a,b)=>{const z=raw[s][k];return z&&z[a]!=null&&z[b]!=null?Math.round((z[b]-z[a])*10)/10:null};
  D.push=(fr.pushes||[]).filter(p=>!p.artifact&&p.k!=null||(p.ans==null&&!p.artifact)).map(p=>{const m=page?p.m:p.m-555,a0=p.am==null?null:page?Math.floor(p.am):M(p.am),sd=p.side,dir=p.dir===1||p.dir==='▲'?1:-1,ans=p.held||(page?p.ans:p.ans&&p.ans!=='NAHI'?null:p.ans);
    const known=ans==null?Infinity:p.held_m!=null?p.held_m-555:page?a0+(a0-m<4?1:0):a0,want=ans==='TOOT'?-1:ans==='NAHI'||ans==null?0:1;let x=null,two=false;
    if(want&&a0!=null){if(p.chg!=null){x=p.chg;two=p.via==='band'}else{const b=band(sd.toLowerCase(),p.k,m,a0),o=own(sd.toLowerCase(),p.k,m,a0);if(o!=null&&o*want>0)x=o;else if(b!=null&&b*want>0){x=b;two=true}}if(x!=null&&x*want<=0)x=null}
    return [m,known,dir,Math.abs(p.lots),p.k,sd,ans,x,p.who||null,two,a0]}).filter(p=>p[0]>=0&&p[0]<n);
  const cx=fr.ctx||{};
  D.big=(page?fr.bada||[]:(cx.bada||[]).filter(b=>b.time&&b.p!=null).map(b=>[M(b.time),b.p,b.side,b.lots,b.rec?istMin(b.rec):M(b.time)+5])).map(b=>[b[0],b[1],b[2],b[3],Math.max(b[0]+4,Math.floor(b[4]??b[0]+5))]);
  D.sides=(fr.sides||[]).map(x=>Array.isArray(x)?x:[M(x.t),x.c,x.p]);
  D.dec=page?(fr.decode||[]).map(x=>[x[0],x[1],(x[2]||[])[1]||'']):(cx.decode||[]).map(x=>[M(x.T),x.call||'?',(x.lines||[])[1]||'']);
  D.arm=(page?fr.zarm||[]:(fr.zone||[]).filter(z=>z.kind==='arm').map(z=>[M(z.t),z.side,z.level])).map(x=>[x[0]+2,x[1],x[2]]);
  D.words=page?(fr.words||[]).map(x=>[x[0],x[1]]):(fr.mstate||[]).map((x,i)=>[at[i],x.word]).filter((x,i,a)=>x[1]&&(!i||a[i-1][1]!==x[1]));
  const lv=page?fr.levels||{}:Object.assign({},cx.levels,cx.vp?{VAH:cx.vp.vah,VAL:cx.vp.val}:{});D.lv=['PDH','PDL','PWH','PWL','VAH','VAL'].filter(k=>lv[k]!=null).map(k=>[k,lv[k]]);D.pdc=lv.PDC??null;
  // the plan: its word on every signal (exec.marks), its trades and how they ended (exec.plan_b)
  D.startM=/^\d\d:\d\d/.test(fr.live_from||'')&&M(fr.live_from)>0?M(fr.live_from):null;
  const ex=fr.exec||{},mk={},cd={};for(const m of ex.marks||[])mk[m.t+m.side]=m;for(const z of fr.zone_cards||fr.zcards||[])cd[z.t+z.side]=z;
  const PW={TAKEN:'TAKE',TAKE:'TAKE',SKIP:'SKIP',HOLD:'HOLD','IN TRADE':'IN TRADE',PAPER:'PAPER',DONE:'DONE'};
  const S0=page?(fr.signals||[]).map(x=>({m:x.m,side:x.side,px:x.px,stop:x.stop,grade:x.grade,word:PW[x.word]||null,label:x.label,checks:x.checks,why:x.label,at:x.at_m,card:cd[x.t+x.side]}))
    :(ex.signals||[]).map(x=>{const q=mk[x.t+x.side]||{};return {m:M(x.t),side:x.side,px:x.px,stop:x.ext,grade:x.grade,word:PW[q.word]||PW[x.b]||null,label:q.label,checks:q.checks,why:q.label,vw:x.vw,card:cd[x.t+x.side]}});
  const ends={},exl=x=>/EXIT (BUY|SELL) ([+\-−]?\d+)/.exec(x.label||'');for(const t of (ex.plan_b||{}).trades||[])ends[t.t+t.side]={m:M(t.x),why:t.why,pts:t.pts};
  if(!ex.plan_b)S0.forEach((x,i)=>{const g=exl(x);if(!g)return;for(let j=i-1;j>=0;j--){const y=S0[j];if(y.side===g[1]&&y.word==='TAKE'){ends[T(y.m)+y.side]=ends[T(y.m)+y.side]||{m:x.m+2,why:x.word==='TAKE'?'FLIP':'TRAIL-SIGN',pts:+g[2].replace('−','-')};break}}});
  const endsOf=x=>{const g=exl(x);if(!g)return null;const t=S0.filter(y=>y.side===g[1]&&(ends[T(y.m)+y.side]||{}).m===x.m+2).pop();return {side:g[1],pts:t?ends[T(t.m)+t.side].pts:+g[2].replace('−','-')}};
  D.sig=S0.filter(x=>x.m>=0&&x.m+2<n&&x.px!=null&&x.stop!=null).sort((a,b)=>a.m-b.m).map(x=>sigOf(D,Object.assign(x,{end:ends[T(x.m)+x.side],ends:endsOf(x)})));
  D.planWhy=page?null:!fr.exec?(idx==='NIFTY'?'the server sent no plan':`the plan reads NIFTY only, not ${idx}`):ex.ok===false?words(ex.why)||'the plan could not check':!ex.signals&&(ex.marks||[]).length?'this server sends the plan\'s words but not its prices. Restart TapeMap after the close':null;
  D.plan=page||!ex.ok?null:{state:ex.state||null,line:ex.line||null};D.catchup=(fr.catchup||{}).line||null;
  D.gaps=((fr.health||{}).notes||[]).slice();D.liveFrom=fr.live_from||null;
  return D}
// a saved jarvis6-day file, dressed as a frame, so jarvis3's page can hold it while this view draws it (its own chart then has candles only)
function frameOf(d){
  const n=d.o.length,mins=d.o.map((_,i)=>T(i)),lad={},ks=((d.chain||{}).ks||[]),fill=a=>{let v=(a||[]).find(x=>x!=null)??0;return mins.map((_,i)=>v=(a||[])[i]??v)};
  mins.forEach((t,i)=>{const z={ce:{},pe:{}};for(const s of ['ce','pe'])for(const k of ks){const v=((d.chain[s]||{})[k]||[])[i];if(v!=null)z[s][k]=v}lad[t]=z});
  const c=fill(d.c),mid=c[n-1],near=ks.slice().sort((a,b)=>Math.abs(a-mid)-Math.abs(b-mid)).slice(0,7).sort((a,b)=>a-b);
  return {ok:true,_page:d,day:d.day,idx:d.idx,step:d.step||50,lot:d.lot||65,mins,fut:c,fo:fill(d.o),fhi:fill(d.h),flo:fill(d.l),spot:fill(d.spot),delta:d.delta,vwap:fill(d.vwap),sd:fill(d.sd),oi:fill(d.oi),bnf:fill(d.bnf),sx:fill(d.sx),
    ladder:lad,strikes:near,fvol:mins.map(()=>0),vol:mins.map(()=>0),oi_src:[],wf_ce:null,wf_pe:null,timeline:mins.map(t=>({t,fronts:[]})),verdict:{BUY:{},SELL:{}},pushes:[],fights:[],runs:[],zone:[],sides:[],holes:[],chain_missing:[],live_from:d.live_from||'09:15',health:{notes:d.health||[],dext:{minutes:n}}}}
const istMin=s=>{const d=new Date((s+19800)*1000);return d.getUTCHours()*60+d.getUTCMinutes()-555};
// what the tabs work out of the chain: OI Flow (change since the open and over 30 minutes), Speed (nine strikes, 5 minutes), five-minute blocks
function chainReads(D){
  const {KS,raw,step}=D,n=D.c.length,F0={ce:{},pe:{}};D.oif=Array(n).fill(null);D.spd=Array(n).fill(null);D.W=[];
  const dd=(s,m,b)=>{let t=0,q=0;for(const k of KS){const a=raw[s][k];if(a[m]!=null&&a[b]!=null){t+=a[m]-a[b];q++}}return q?Math.round(t*10)/10:null},i0=D.seen.indexOf(true);if(i0<0)return;
  for(const s of ['ce','pe'])for(const k of KS){let f=null,hi=-1e9,lo=1e9;F0[s][k]=raw[s][k].map(v=>{if(v!=null){f=f??v;hi=Math.max(hi,v-f);lo=Math.min(lo,v-f)}return Math.max(hi,-lo,1e-5)})}
  for(let m=0;m<n;m++){if(!D.seen[m])continue;const c=dd('ce',m,i0),p=dd('pe',m,i0),b=m-30>=i0?m-30:null;if(c!=null&&p!=null)D.oif[m]=[c,p,b==null?null:dd('ce',m,b),b==null?null:dd('pe',m,b)];
    if(m<5||!D.seen[m-5])continue;const q=KS.slice().sort((a,b)=>Math.abs(a-D.s[m])-Math.abs(b-D.s[m])||a-b).slice(0,9),row=[];
    for(const s of ['ce','pe']){let v=0,fl=0,ok=q.length===9;for(const k of q){const a=raw[s][k];if(a[m]==null||a[m-5]==null){ok=false;break}v+=(a[m]-a[m-5])/5;fl+=.05/15*F0[s][k][m]}row.push(ok?v:null,ok?fl:null)}if(!row.includes(null))D.spd[m]=row}
  const prev={ce:[],pe:[]};for(let m=5;m<n;m+=5){const at=KS.reduce((a,k)=>Math.abs(k-D.s[m])<Math.abs(a-D.s[m])?k:a,KS[0]),q=KS.filter(k=>Math.abs(k-at)<=6*step);
    for(const s of ['ce','pe']){let x=0,all=0,c=0,top=null,tv=0;for(const k of q){const a=raw[s][k];if(a[m]==null||a[m-5]==null)continue;const v=a[m]-a[m-5];x+=v;all+=a[m];c++;if(Math.abs(v)>=Math.abs(tv)){tv=v;top=k}}if(!c)continue;const p=prev[s],b=p.length>=3?med2(p.map(Math.abs)):null;p.push(x);D.W.push([m,s,Math.round(x*10)/10,b?Math.abs(x)/b:null,top,all])}}}
const med2=a=>{const b=[...a].sort((x,y)=>x-y),h=b.length>>1;return b.length%2?b[h]:(b[h-1]+b[h])/2};
// Validate's fights: a closed five-minute block of 1.5x the day's normal or more, and whether price went with it
function fights5(D){const nets=[];D.V=[];for(let a=0;a+4<D.c.length;a+=5){if(D.gap(a,a+4)){D.V.push([a+4,0,0,0,0,1]);continue}const net=sum(D.d,a,a+4),md=nets.length>=6?med2(nets.map(Math.abs)):null;nets.push(net);if(!md||Math.abs(net)<1.5*md){D.V.push([a+4,0,Math.abs(net),0,0]);continue}
  const s=net>0?1:-1,mv=(D.c[a+4]-D.o[a])*s,half=.0004*D.s[a]/2,ab=mv<=-half,pr=!ab&&mv<half;D.V.push([a+4,pr?0:ab?-s:s,Math.abs(net),ab?1:0,pr?s:0])}}   // INITIATIVE, ABSORBED, PRESSING (docs/validate2/app/engine.js)
/* ------------------------------------------------------------ built once per frame -- */
function boot(D){if(D.BR)return D.BR;const B=brain(D),MO=moments(D),C=story(D,B,MO),WL={1:[],'-1':[]},bs=[];
  for(let m=0;m<D.c.length;m++){const a=[];for(let k=Math.max(0,m-4);k<=m;k++)a.push(D.c[k]-D.s[k]);bs.push(med(a))}
  for(const sd of [1,-1])for(let m=0;m<D.c.length;m++){const w=wall(D,m,sd);WL[sd].push(w&&m-w.at<=3?{k:w.k,y:w.k+bs[m],now:w.now,st:w.st}:null)}
  return D.BR={B,MO,C,WL,bs}}
function pathPx(D,m,f){const o=D.o[m],h=D.h[m],l=D.l[m],c=D.c[m],Q=c>=o?[o,l,h,c]:[o,h,l,c],L=[0,1,2].map(i=>Math.abs(Q[i+1]-Q[i])),S=L[0]+L[1]+L[2]||1;let g=f*S,hi=o,lo=o,x=o;
  for(let i=0;i<3;i++){if(g>=L[i]){g-=L[i];x=Q[i+1];hi=Math.max(hi,x);lo=Math.min(lo,x)}else{x=Q[i]+(Q[i+1]-Q[i])*(L[i]?g/L[i]:0);hi=Math.max(hi,x);lo=Math.min(lo,x);break}}return {x:Math.round(x*10)/10,hi,lo}}
// ---- the one word, minute by minute (first-guess rules, words only). step() also runs on a minute still forming ----
const P={run:1.5,drift:1.3,fast:2};
function brain(D){
  const N=D.c.length,R=[],F=[],D3=[],UU=[],B=[];
  // spot that stops printing (closing auction) is not used as if it were live
  if(!D.s0){D.s0=D.s.slice();D.sf=[];let shut=null;for(let i=0;i<N;i++){if(i>CHAIN&&D.rows[i]==null){D.sf.push(CHAIN);continue}let j=i;while(j>0&&D.s0[j-1]===D.s0[i])j--;if(shut==null&&i>355&&j>=355&&i-j>=1)shut=j;if(shut!=null)j=shut;const fz=(shut!=null&&D.s0[i]===D.s0[shut])||(shut==null&&i-j>=5);D.sf.push(fz?j:null);if(fz)D.s[i]=Math.round((D.c[i]-(D.c[j]-D.s0[j]))*10)/10}}
  const h5=Math.max(...D.h.slice(0,5)),l5=Math.min(...D.l.slice(0,5));
  const init={word:'OPENING',since:0,why:'',side:0,ext:null,extm:0,line:null,pb:null,trad:null,traded:-99,box:null,evt:null,flip:0,lk:''};
  function step(p,i,b,part){
    const s={...p,evt:null},H=j=>j===i?b.h:D.h[j],Lw=j=>j===i?b.l:D.l[j],C=j=>j===i?b.c:D.c[j],q=part?i-1:i,U=.001*b.c;
    s.d3=sum(D.d,q-2,q);s.u3=Math.max(D.fl.q,med(D3.slice(0,q+1).filter(v=>v!=null)));s.u1=UU[Math.max(0,q)]||1;
    let r=null,f=null;const a0=Math.max(0,i-14);let hi=-1e9,lo=1e9;for(let k=a0;k<=i;k++){hi=Math.max(hi,H(k));lo=Math.min(lo,Lw(k))}
    if(i>=15){r=hi-lo;f=0;for(let k=q-14;k<=q;k++)f+=Math.abs(D.d[k])}
    s.hi=hi;s.lo=lo;s.net15=sum(D.d,q-14,q);
    const quiet=!part&&i>=45&&!s.word.startsWith('FALL')&&s.word!=='BOUNCING'&&r<=.67*med(R.slice(0,i-14))&&!D.gap(q-14,q)&&f<=.67*med(F.slice(0,i-14).filter(v=>v!=null));
    const say=(w,y,k)=>{if(w!==s.word||k){s.word=w;s.since=i}s.why=y};
    let nw=false;
    if(i>=5){
      if(!s.side){if(b.h>h5||b.l<l5){s.side=b.h>h5?1:-1;s.ext=s.side>0?b.h:b.l;s.extm=i;s.line=s.side>0?l5:h5;s.lk=`first-5-minute ${s.side>0?'low':'high'}`;s.evt={k:'open',t:`first-5-minute ${s.side>0?'high':'low'} broke`,lv:s.side>0?h5:l5}}}
      else if(s.side>0?b.l<=s.line:b.h>=s.line){const old=s.line,os=s.side;s.side=-os;s.line=s.ext;s.lk=`the ${T(s.extm)} ${os>0?'high':'low'}`;s.flip=i;s.ext=s.side<0?b.l:b.h;s.extm=i;s.pb=null;s.traded=i;s.trad={lv:old,side:os,m:i};s.evt={k:'line',lv:old}}
      else if(s.side>0?b.h>s.ext:b.l<s.ext){nw=true;const pe=s.ext;if(s.pb!=null&&s.side*(pe-s.pb)>=U){s.line=s.pb;s.lk='last pullback';s.evt={k:'break',t:`${s.side>0?'high':'low'} ${f0(pe)}f broke`,lv:pe,was:s.extm}}s.ext=s.side>0?b.h:b.l;s.extm=i;s.pb=null}
      else{const x=s.side>0?b.l:b.h;s.pb=s.pb==null?x:s.side>0?Math.min(s.pb,x):Math.max(s.pb,x)}
    }
    const S=s.side,ud=S>0?'UP':'DOWN',who=S>0?'buyers':'sellers',push=S*s.d3>=3*s.u3;
    const g3=S*(b.c-C(Math.max(0,i-3)));
    // the fall is measured from the swing high of the last 20 minutes itself, and it ends when half of it is taken back
    let rx=-1e9,rxm=i,pl=1e9;for(let k=Math.max(s.flip,i-19,0);k<=i;k++){const x=S>0?H(k):-Lw(k);if(x>=rx){rx=x;rxm=k}}for(let k=rxm;k<=i;k++)pl=Math.min(pl,S>0?Lw(k):-H(k));
    const pull=S?rx-S*b.c:0,took=S?S*b.c-pl:0,depth=rx-pl,run=s.word.startsWith('RUNNING'),turned=took>=Math.max(.5*depth,.6*U);
    const back=S>0?'FALLING BACK':'BOUNCING',isBack=s.word==='FALLING BACK'||s.word==='BOUNCING';
    const wait=i-s.since<(run?0:10),given=S&&!turned&&((pull>=(run?Math.max(P.run*U,s.line!=null?.5*S*(s.ext-s.line):0):P.fast*U)&&g3<=0)||(!wait&&pull>=P.drift*U&&S*s.d3<=-2*s.u3&&g3<=-U)||(/^(DRIFTING|OPENING )/.test(s.word)&&i>=30&&pull>=P.drift*U&&S*(b.c-C(i-10))<=-.5*U&&S*s.d3<0&&g3<=0));
    // sideways: half an hour inside a small range, no net move, no new high or low for 20 minutes
    let h30=-1e9,l30=1e9;for(let k=Math.max(0,i-29);k<=i;k++){h30=Math.max(h30,H(k));l30=Math.min(l30,Lw(k))}
    const flat=!part&&i>=60&&i-s.extm>=20&&i-s.traded>=20&&h30-l30<=3.2*U&&Math.abs(b.c-C(i-29))<=U&&b.c<h30&&b.c>l30;
    if(s.evt&&s.evt.k==='line'){say('LINE',`${s.trad.side>0?'up':'down'} move broke its line`,1);s.box=null}
    else if(S&&i<30)say('OPENING '+ud,s.evt?s.evt.t:s.why);
    else if(s.word==='LINE'&&i-s.traded<3)0;
    else if(S){
      const out=s.box&&(b.h>s.box.hi||b.l<s.box.lo),boxed=s.word==='DEAD'||s.word==='SIDEWAYS';
      if(boxed&&!out)0;
      else if((nw||s.evt)&&push){say('RUNNING '+ud,s.word.startsWith('RUNNING')?s.why:s.evt?s.evt.t:`new ${S>0?'high':'low'}, ${who} pushing`);s.box=null}
      else if(boxed){const o=b.h>p.box.hi?1:-1;say(o===S?'DRIFTING '+ud:back,`${s.word==='DEAD'?'woke up':'left the range'} ${o>0?'over '+nf(p.box.hi,1):'under '+nf(p.box.lo,1)}f`);s.box=null}
      else if(given&&!isBack){say(back,'');s.box=null}
      else if(flat&&!wait){say('SIDEWAYS','');s.box={lo:S>0?Math.max(l30,s.line):l30,hi:S<0?Math.min(h30,s.line):h30}}
      else if(s.word.startsWith('RUNNING')){if(i-s.extm>=10||(i-s.extm>=4&&S*s.d3<=-s.u3))say('DRIFTING '+ud,`no new ${S>0?'high':'low'} since ${T(s.extm)}`)}
      else if(quiet&&i-s.since>=8&&b.c<hi&&b.c>lo){say('DEAD','');s.box={lo:S>0?Math.max(lo,s.line):lo,hi:S<0?Math.min(hi,s.line):hi}}
      else if(isBack){if(nw||(turned&&!wait))say('DRIFTING '+ud,nw?`new ${S>0?'high':'low'}`:'took back half')}
      else if(!s.word.startsWith('DRIFTING'))say('DRIFTING '+ud,s.why);
    }
    s.pull=pull;s.rxm=rxm;s.trad3=s.trad&&i-s.trad.m<3?s.trad:null;
    return s;
  }
  let s=init;
  for(let i=0;i<N;i++){
    UU.push(med(D.dr.slice(0,i+1).filter(v=>v!=null).map(Math.abs))||1);D3.push(D.gap(i-2,i)?null:Math.abs(sum(D.d,i-2,i)));
    if(i>=15){let hi=-1e9,lo=1e9,f=0;for(let k=i-14;k<=i;k++){hi=Math.max(hi,D.h[k]);lo=Math.min(lo,D.l[k]);f+=Math.abs(D.d[k])}R.push(hi-lo);F.push(D.gap(i-14,i)?null:f)}
    s=step(s,i,{h:D.h[i],l:D.l[i],c:D.c[i]});B.push(s);
  }
  B.part=(m,pp)=>step(m?B[m-1]:init,m,{h:pp.hi,l:pp.lo,c:pp.x},true);
  return B;
}
// ---- walls: the biggest writers among the next four strikes ahead ----
function wall(D,m,side,n=4,live=null){
  if(D.rd[m]<0)return null;const s=live??D.s[m],K=D.ks.map((k,i)=>({k,i})).filter(x=>side>0?x.k>=s:x.k<=s);const a=(side>0?K.slice(0,n):K.slice(-n)),A=side>0?D.ce:D.pe;
  if(!a.length)return null;let b=a[0];for(const x of a)if(A[x.i][m]>A[b.i][m])b=x;
  const key=side>0?'_wu':'_wd';if(!D[key]){D[key]=[];let pk=null;for(let j=0;j<D.c.length;j++){const sj=D.s[j],Kj=D.ks.map((k,i)=>({k,i})).filter(x=>side>0?x.k>=sj:x.k<=sj),aj=side>0?Kj.slice(0,4):Kj.slice(-4);if(!aj.length||D.rd[j]<0){D[key].push(null);continue}let t=aj[0];for(const x of aj)if(A[x.i][j]>A[t.i][j])t=x;const o=aj.find(x=>x.k===pk);if(o&&A[t.i][j]<1.1*A[o.i][j])t=o;pk=t.k;D[key].push(t)}}
  if(D[key][m]&&(live==null||side*(D[key][m].k-live)>=0))b=D[key][m];
  const now=A[b.i][m],p=A[b.i][Math.max(0,m-3)],p15=A[b.i][Math.max(0,m-15)],at=D.rd[m],cmp=now!=null&&p!=null&&at===m&&D.seen[Math.max(0,m-3)],ch=cmp?now-p:0,own=D.fl===SMALL;
  // adding / closing is a NIFTY-sized limit (2 L and 4%); another index has no limit set, so its change is printed bare
  const st=!cmp||own?'':ch<=-Math.max(2,.04*p)?'closing':ch>=Math.max(2,.04*p)?'adding':'steady';
  return {k:b.k,side,now,p,p15,ch,at,basis:D.c[m]-s,fut:b.k+D.c[m]-s,away:Math.abs(b.k-s),st,oi:`${oiN(now)} L${at!==m?` at ${T(at)}`:st?`, ${st}`:cmp&&own?`, ${sn(ch,1)} in 3 min`:''}`};
}
const oiN=v=>v==null?'–':nf(v,Math.abs(v)<20?1:0);

// ---- the trade: four checks, side by side. The premium is shown in its own box and never counted: most of it is price again ----
const LIM={all:3,flow:2};
function checks(D,B,m,tr){
  const s=tr.side,d3=sum(D.d,m-2,m),u=LIM.flow*B[m].u3,o=[],fl=s*d3,g3=D.gap(m-2,m),wh=`${D.fw}${d3>=0?'buyers':'sellers'}`;
  if(g3>2)o.push({k:'Flow',v:0,t:'order flow not read',say:''});else o.push({k:'Flow',v:fl>=u?1:fl<=-u?-1:0,t:`${wh} ${nf(d3)} in ${g3?`${3-g3} of 3`:'3'} min`,say:`${wh} ${LT(d3)}`});
  const w=wall(D,m,s);
  if(w&&!(D.seen[m]&&D.seen[Math.max(0,m-5)]))o.push({k:s>0?'Call writers':'Put writers',v:0,t:D.seen[m]?'no chain 5 min ago':D.noCh(m)==='chain ended'?'chain ended 15:30':'chain not read',say:''});
  else if(w){const A=s>0?D.ce:D.pe,i=D.ks.indexOf(w.k),ch=A[i][m]-A[i][Math.max(0,m-5)],pc=ch/A[i][Math.max(0,m-5)];o.push({k:s>0?'Call writers':'Put writers',v:pc>=.05?-1:pc<=-.05?1:0,t:Math.abs(ch)<(D.fl===SMALL?.05:.5)?`${nf(w.k)}s unchanged`:`${nf(w.k)}s ${sn(ch,D.fl===SMALL?1:0)} L in 5 min`,say:`${s>0?'call':'put'} writers ${ch<0?'closing':'adding'} at ${nf(w.k)}s`})}
  else o.push({k:s>0?'Call writers':'Put writers',v:0,t:D.rd[m]<0?'no chain yet':'no strike near',say:''});
  const g=a=>{const x=a[Math.max(0,m-10)],y=a[m];return x==null||y==null?0:(y-x)/x*1e4},q=[g(D.c),g(D.bn),g(D.sx)],gone=stopped(D.bn,m)!=null||stopped(D.sx,m)!=null,up=gone?0:q.filter(x=>x>LIM.all).length,dn=gone?0:q.filter(x=>x<-LIM.all).length;
  o.push({k:'All three',v:(s>0?up:dn)===3?1:(s>0?dn:up)===3?-1:0,t:up===3?'all rising':dn===3?'all falling':gone?'the other two stopped':'not together',say:up===3?'all three rising':'all three falling'});
  const U=.001*D.c[m],mv=s*(D.c[m]-D.c[Math.max(0,m-5)]),raw=D.c[m]-D.c[Math.max(0,m-5)];
  o.push({k:'Price',v:mv>=.5*U?1:mv<=-.5*U?-1:0,t:`${sn(raw)} pts in 5 min`,say:`price ${raw>=0?'up':'down'} ${nf(raw)} in 5 min`});
  return o;
}
const lineAt=(tr,m)=>{let x=tr.line;for(const v of tr.moves||[])if(v[0]<m)x=v[1];return x};
const noiseAt=(D,m)=>{const r=[];for(let k=Math.max(0,m-14);k<=m;k++)r.push(D.h[k]-D.l[k]);return med(r)};
// inside a minute only what traded after the click counts: the path from f0 to f1 against a line
function pathHit(D,m,f0,f1,side,line){if(line==null||f0==null||f0>=1||f1<=f0)return false;for(let i=1;i<=20;i++){const x=pathPx(D,m,f0+(f1-f0)*i/20).x;if(side>0?x<=line:x>=line)return true}return false}
const roomFor=(D,m,px)=>Math.max(.0005*px,1.5*noiseAt(D,m));
const lead=ck=>ck.reduce((s,x)=>s+Math.sign(x.v),0),wordOf=n=>n>0?'WITH YOU':n<0?'AGAINST YOU':'NOBODY HAS IT';
// the word holds: a lead of two checks changes it at once, anything smaller must stay three closed minutes.
// TURNING is only for a trade that was well in front and is giving it back
function tradeRun(D,B,tr,upto){
  const own=!tr.srv,at=tr.at??tr.m;let best=0,st=null,since=tr.m,hit=null,hitLine=null,calm=0,pend='',pn=0;
  for(let m=tr.m;m<=upto;m++){
    if(!hit&&tr.hit0&&m>=tr.hit0[0]){hit=tr.hit0[0];hitLine=tr.hit0[1]}                        // seen on the live tick
    const fav=m===tr.m?0:tr.side*((tr.side>0?D.h[m]:D.l[m])-tr.px),line=lineAt(tr,m),mv=(tr.moves||[]).filter(v=>v[0]===m&&v[2]!=null).pop();
    if(own&&!hit&&m===tr.m&&pathHit(D,m,tr.f,1,tr.side,tr.line)){hit=m;hitLine=tr.line}
    if(own&&!hit&&m>at&&line!=null&&(tr.side>0?D.l[m]<=line:D.h[m]>=line)){hit=m;hitLine=line}
    if(!hit&&mv&&!mv[3]&&pathHit(D,m,mv[2],1,tr.side,mv[1])){hit=m;hitLine=mv[1]}
    const ck=checks(D,B,m,tr),n=lead(ck),ag=ck.filter(x=>x.v<0),nb=!hit&&fav>best;if(nb)best=fav;
    const flip=tr.own&&m>tr.m&&B[m].side===-tr.side,now=tr.side*(D.c[m]-tr.px),front=best>=1.5*roomFor(D,m,tr.px)&&now>0,want=wordOf(n);
    pn=want===pend?pn+1:1;pend=want;calm=n>0?calm+1:0;
    let w=st;
    if(hit)w='LINE TRADED';
    else if(st==null)w=want;
    else if(flip||(ag.length>=2&&ag.some(x=>/Flow|writers/.test(x.k))))w=front?'TURNING':'AGAINST YOU';
    else if(st==='TURNING'&&now<=0)w=n>0?'WITH YOU':'AGAINST YOU';                         // the lead is gone: it is not turning any more
    else if(st==='TURNING'&&!nb&&calm<3)0;
    else if(want!==st&&(Math.abs(n)>=2||pn>=3))w=want;
    const rm=roomFor(D,m,tr.px);if(w==='WITH YOU'&&n<=0&&now<-rm)w=n<0?'AGAINST YOU':'NOBODY HAS IT';else if(w==='AGAINST YOU'&&n>=0&&now>rm&&!flip)w=n>0?'WITH YOU':'NOBODY HAS IT';   // steady, but never against both the checks and the points
    if(w!==st){since=m;st=w}
  }
  const u=Math.max(0,upto),b=B[u],line=hitLine??lineAt(tr,upto+1),ck=checks(D,B,u,tr);
  const offer=!own||hit||upto<tr.m||line==null?null:b.side===tr.side&&tr.side*(b.line-line)>0?b.line:null;
  return {st:st??wordOf(lead(ck)),since,best,line,hit,offer,ck};
}
// the line of a new trade: the nearest low (or high) that really traded and leaves room. None if price is at the extreme of the day
function firstLine(D,m,side,px,b,pp){const need=roomFor(D,m,px),ex=n=>{let x=side>0?pp.lo:pp.hi;for(let k=Math.max(0,m-n+1);k<=m;k++)x=side>0?Math.min(x,D.l[k]):Math.max(x,D.h[k]);return x};const c=[b.side?(b.side===side?b.line:b.ext):null,ex(15),ex(30),ex(60),ex(400)].filter(x=>x!=null&&side*(px-x)>=need);
  if(c.length)return side>0?Math.max(...c):Math.min(...c);const g=D.sig.filter(g=>g.k<=m&&g.s===side&&sigSt(g,m).on&&side*(px-g.stop)>=.0005*px).pop();return g?g.stop:null}   // nothing with room: the plan's own stop, if it is in this trade too
// why there is no line, in true words
const openPlan=(D,m,side)=>D.sig.filter(g=>g.k<=m&&g.s===side&&sigSt(g,m).on).pop();
function noLine(D,m,side,px,pp,far,ent){if(far!=null)return `the nearest line, ${f0(far)}f, is ${nf(ent-far)} from your entry, too far`;const g=openPlan(D,m,side),pd=g?side*(px-g.stop):0;if(g&&pd>=0&&pd<.0005*px)return `the plan's stop ${f0(g.stop)}f is ${nf(pd)} away, too close for a line`;
  let x=side>0?pp.lo:pp.hi;for(let k=0;k<=m;k++)x=side>0?Math.min(x,D.l[k]):Math.max(x,D.h[k]);const d=side*(px-x);return d<.0002*px?'price is at the edge of the day':`the day's ${side>0?'low':'high'} is ${nf(d)} away, too close for a line`}

// ---- big money: one mark per hit, at its own minute. Once drawn it never moves and never changes its name ----
function moments(D){
  const A=D.d.map(Math.abs),facts=[],nrm=[],n3=[],mv=[];
  for(let m=0;m<D.c.length;m++){nrm.push(Math.max(D.fl.q1,med(A.filter((v,k)=>k<m&&D.dr[k]!=null))));mv.push(m<3?0:Math.abs(D.c[m]-D.c[m-3]));n3.push(Math.max(.00015*D.c[m],med(mv.slice(3,m+1))))}
  // futures: 6x the day's normal minute, or 1,000 lots at any time. The first ten minutes have no normal yet
  for(let m=0;m<D.c.length;m++){const r=m<10?null:A[m]/nrm[m];if(A[m]>=D.fl.hit||(r!=null&&r>=6))facts.push({id:'F'+m,t:'F',m,k:m,a:m,s:Math.sign(D.d[m]),lots:A[m],r})}
  // or two or three minutes in a row on one side: 8x a normal minute and 600 lots together, when none of them is a hit alone
  const solo=new Set(facts.map(f=>f.m));let lastRun=-9;for(let m=11;m<D.c.length;m++){for(const n of [2,3]){const a=m-n+1;let ok=a>lastRun,q=0;for(let k=a;k<=m;k++){if(solo.has(k)||Math.sign(D.d[k])!==Math.sign(D.d[m])||A[k]<2*nrm[k])ok=false;q+=A[k]}if(ok&&q>=8*nrm[m]&&q>=D.fl.run){facts.push({id:'F'+m,t:'F',m,k:m,a,run:n,s:Math.sign(D.d[m]),lots:q,r:q/nrm[m]/n});lastRun=m;break}}}
  // big prints: the most lots at one price in five minutes, from the minute they reached the log
  for(const [m,p,s,lots,k] of D.big)if(!facts.some(f=>f.t==='F'&&f.s===s&&f.m>=m&&f.m<=m+4&&f.lots>lots))facts.push({id:'B'+m,t:'B',m,k,a:m,s,lots,px:p,r:null});
  // option OI in five-minute blocks: twice the normal block and 8 L, or 40 L before there is a normal.
  // It takes a side only if price did not go the other way in the same five minutes
  for(const [m,sd,x,r,top,oiAll] of D.W)if(r==null?Math.abs(x)>=D.fl.oi0:r>=2&&Math.abs(x)>=(D.fl.oi||.02*oiAll)){const s=(sd==='ce'?-1:1)*Math.sign(x),pm=D.c[m]-D.c[m-5],ok=s*pm>=-.5*n3[m];facts.push({id:'W'+m+sd,t:'W',m,k:m,a:m-4,s:ok?s:0,s0:s,sd,x,r,top,pm})}
  // pushes into a strike: closed = its writers cut, added = they stayed and added
  for(const [m,k,dir,lots,strike,sd,ans,x,who,two] of D.push){if(!/^(TOOT|TIKI|PHANS)$/.test(ans||''))continue;const cut=ans==='TOOT',buyers=ans==='TIKI'&&who==='KHAREEDAR';facts.push({id:'P'+m,t:'P',m,k,a:m-1,s:buyers?0:cut||ans==='PHANS'?dir:-dir,dir,cut,ans,buyers,lots,strike,sd,x,two})}
  facts.sort((a,b)=>a.k-b.k||a.m-b.m);
  const hit=(x,y)=>x.a<=(y.t==='P'?y.k:y.m)&&y.a<=(x.t==='P'?x.k:x.m);
  for(const f of facts)f.with=f.t==='B'?[]:facts.filter(g=>g!==f&&g.t!=='B'&&g.s&&g.s===f.s&&hit(f,g));
  return {facts,nrm,n3};
}
const oiT=f=>`${oiN(f.x)} L ${f.sd==='ce'?'calls':'puts'} ${f.x<0?'closed':'added'}`;
const oiRead=f=>`${f.sd==='ce'?'call':'put'} writers ${f.x<0?'leaving':'coming in'}`;
const wallX=f=>`${f.x==null?'':oiN(f.x)+' L '}${f.sd==='CE'?'calls':'puts'} ${f.cut?'closed':'added'} near ${nf(f.strike)}`;
// what one mark says at minute m: only the facts known by then
function mark(D,MO,f,m){
  if(f.k>m)return null;
  const w=f.with.filter(g=>g.k<=m),at=f.m,px=f.px??D.c[at],F=f.t==='F'?f:null,Bp=f.t==='B'?f:null,W=f.t==='W'?f:null,P=f.t==='P'?f:null;
  const lvl=F?(F.lots>=D.fl.big||F.r>=20?3:F.lots>=D.fl.hit||F.r>=8?2:1):W?(W.r==null||W.r>=4?3:W.r>=2.8?2:1):Bp?2:1;
  const L=lvl===3&&!f.s?2:lvl,sig=Bp?Bp.lots/500:F?(F.r==null?F.lots/170:Math.max(F.r/6,F.lots/500)):W?(W.r==null?1.5:W.r/2)*(f.s?1:.7):.5;
  const end=(P?P.k:at)+3,p0=P?D.c[P.k]:D.c[at],n=MO.n3[Math.min(m,end)];
  let res='wait',move=null;if(!f.s)res='none';else if(m>=end){move=f.s*(D.c[end]-p0);res='done'}
  const head=F||Bp?`${nf(f.lots)} ${D.fw}lots ${f.s>0?'bought':'sold'}`:W?oiT(W):wallX(P);
  const size=Bp?`at one price, ${f0(Bp.px)}f`:F?(F.r==null?'opening, no normal yet':`${F.run?`${F.run} minutes, `:''}${F.r<10?F.r.toFixed(1):nf(F.r)}× normal`):W?(W.r==null?'opening, no normal yet':`${W.r.toFixed(1)}× normal`):`after ${nf(P.lots)} ${D.fw}lots ${P.dir>0?'bought':'sold'}`;
  const after=res==='none'?(W?`but price ${W.pm>0?'rose':'fell'}: no side`:'option buyers, not writers: no side'):res==='wait'?'watching price':'';
  const g=t=>w.filter(x=>x.t===t).sort((a,b)=>Math.abs(b.lots||b.x)-Math.abs(a.lots||a.x))[0],F1=F||g('F'),W1=W||g('W'),P1=P||g('P');
  const board=W1&&D.sides.find(x=>x[0]===W1.m&&x[W1.sd==='ce'?1:2]===(W1.x<0?'COV':'ADD'));
  const V=f.s&&D.V.find(v=>v[1]===f.s&&!v[3]&&v[0]<=m&&v[0]>=f.a&&v[0]-4<=at),V2=F&&D.V.find(v=>v[1]===-f.s&&v[3]&&v[0]<=m&&v[0]>=at&&v[0]-4<=at);
  const tabs=[];if(F1)tabs.push('Flow');if(W1)tabs.push(board?'Board':'OI');if(P1)tabs.push('War');if(V)tabs.push('Validate');
  const rows=[];
  if(F1)rows.push(['Flow',`${nf(F1.lots)} ${D.fw}lots net ${F1.s>0?'bought':'sold'} ${F1.run?`in the ${F1.run} minutes to ${T(F1.m)}`:`in the ${T(F1.m)} minute`}`]);
  if(Bp)rows.push(['Big print',`${nf(Bp.lots)} lots at ${f0(Bp.px)}f, ${T(Bp.m)} to ${T(Bp.m+4)}`],['Logged',`at ${T(Bp.k)}, so it was not on the chart before that`]);
  if(move!=null)rows.push(['First 3 min',`price went ${sn(D.c[end]-p0)==='0'?'nowhere':`${D.c[end]>p0?'up':'down'} ${nf(D.c[end]-p0)}`}`]);
  if(F&&!F.run&&m>F.m&&F.m){const oi=D.oi[F.m+1]-D.oi[F.m-1];if(D.oi[F.m+1]!=null&&Math.abs(oi)>=D.fl.foi)rows.push(['Futures OI',`${sn(oi)} in 2 minutes: ${oi>0?'new positions':'positions closed'}`])}
  if(W1)rows.push(['Option OI',`${oiT(W1)}, ${T(W1.m-4)} to ${T(W1.m)}, most at ${nf(W1.top)}s`]);
  if(W)rows.push(['Reads as',W.s?oiRead(W)+(board?', and the Board agrees':''):`no side: price went ${W.pm>0?'up':'down'} ${nf(W.pm)} while it happened`]);
  if(P1)rows.push(['War',`${wallX(P1)} by ${T(P1.k)}, after ${nf(P1.lots)} ${D.fw}lots ${P1.dir>0?'bought':'sold'}${P1.ans==='PHANS'?', and price went through':P1.buyers?', by option buyers':''}`]);
  if(V)rows.push(['Validate',`${f.s>0?'buyers':'sellers'} won the 5 minutes to ${T(V[0])}`]);
  if(V2)rows.push(['Validate',`price went the other way, 5 minutes to ${T(V2[0])}`]);
  if(F)for(const b of D.big)if(b[4]<=m&&b[2]===f.s&&b[0]<=at&&b[0]+4>=at)rows.push(['Big print',`${nf(b[3])} lots at ${f0(b[1])}f, logged late, at ${T(b[4])}`]);
  for(const e of D.x.flow||[])if((F||Bp)&&e.m<=m&&Math.abs(e.m-at)<=1&&rows.length<9)rows.push(['Flow mark',`${e.kind} at ${T(e.m)}${e.px?`, ${f0(e.px)}f`:''}`]);
  if(F&&L===3&&m>=F.m+3&&D.vw[F.m-1]!=null&&D.vw[F.m+2]!=null){const e=Math.min(m,F.m+2),z=k=>D.vw[k]+2*(D.sd[k]||0)*(D.c[F.m]>=D.vw[F.m-1]?1:-1),a=z(F.m-1),b=z(e);if(Math.abs(b-a)>=.0012*px&&rows.length<9)rows.push(['Your zone',`this minute moved its edge from ${nf(a,1)}f to ${nf(b,1)}f`])}
  if(F&&L===3)rows.push(['Note','net of every trade in that minute, not one buyer']);
  return {id:f.id,s:f.s,at,k:f.k,px,t:f.t,lvl:L,sig,f,res,move,head,size,after,tabs,rows,lots:F||Bp?f.lots:0};
}
const marksAt=(D,MO,m)=>MO.facts.map(f=>mark(D,MO,f,m)).filter(Boolean);
// ---- the story. A chapter opens on the day's open, a futures hit of 20x, option OI at 4x with price, or a broken move;
// and, when half an hour has passed without one, on the next break of a swing high or low. Ten minutes apart ----
function story(D,B,MO){
  const E=[{k:0,a:0,t:'open'}];
  for(const f of MO.facts){if(f.t==='F'&&f.r>=20)E.push({k:f.m,a:f.m,t:'F',f});if(f.t==='W'&&f.s&&f.r>=4)E.push({k:f.m,a:f.m-4,t:'W',f})}
  B.forEach((b,m)=>{if(!b.evt)return;if(b.evt.k==='line')E.push({k:m,a:m,t:'line',lv:b.evt.lv,s:b.trad.side,ext:B[m-1].ext,extm:B[m-1].extm});if(b.evt.k==='break')E.push({k:m,a:m,t:'break',lv:b.evt.lv,s:b.side,was:b.evt.was})});
  E.sort((a,b)=>a.k-b.k||(a.t==='break')-(b.t==='break'));const o=[];
  for(const e of E){const l=o[o.length-1];if(l&&(e.t==='break'?e.k-l.k<30:e.k-l.k<10&&e.t!=='F')){if(e.t==='line')(l.tw=l.tw||[]).push(e.k);continue}o.push({...e,n:o.length+1})}
  return o;
}
function chapText(D,MO,C,c,m){
  const nx=C.find(x=>x.n===c.n+1&&x.k<=m),e=nx?Math.max(c.a,nx.a-1):m,p0=c.a?D.c[c.a-1]:D.o[0],p=D.c[e]-p0,q=sum(D.d,c.a,e),x=(D.oi[e]||0)-(D.oi[Math.max(0,c.a-1)]||0),f=c.f,lv=v=>f0(v)+'f';
  let h='',sh='',l1='',xs='';
  if(c.t==='open'){h=D.pdc==null?`Opens at ${f0(D.o[0])}f`:`Opens ${nf(D.o[0]-D.pdc)} points ${D.o[0]>D.pdc?'up':'down'}`;sh='Open';const w=D.W.filter(r=>r[0]===5&&m>=5),P=w.find(r=>r[1]==='pe'),Q=w.find(r=>r[1]==='ce');l1=P?`Puts ${sn(P[2])} L, calls ${sn(Q[2])} L in 5 minutes`:m<5?'The first five minutes are still open':'No option chain for the first five minutes'}
  if(c.t==='W'){h=oiT(f);sh=`${f.sd==='ce'?'Calls':'Puts'} ${f.x<0?'closed':'added'}`;l1=`Reads as ${oiRead(f)}`;xs=sh}
  if(c.t==='F'){const v=m>=f.m+3?sn(D.c[f.m+3]-D.c[f.m]):null;xs=nf(f.lots);h=`${nf(f.lots)} ${D.fw}lots ${f.s>0?'bought':'sold'}`;sh=`${nf(f.lots)} ${f.s>0?'bought':'sold'}`;l1=`${nf(f.r)}× normal, ${v==null?'watching price':`price ${v} in the next 3 min`}`}
  if(c.t==='line'){const w=c.s>0?'Up':'Down',g=Math.abs(p)<.0002*D.c[e]?'flat':sn(p);h=`${w} move ended, ${g} since`;xs=sh=`${w} move ended`;l1=`${lv(c.lv)} traded. ${c.s>0?'High':'Low'} was ${f0(c.ext)}f, ${T(c.extm)}`}
  if(c.t==='break'){const day=c.s>0?c.lv>=Math.max(...D.h.slice(0,c.k)):c.lv<=Math.min(...D.l.slice(0,c.k)),wd=c.s>0?'high':'low';h=day?`New ${wd} of the day`:`${c.s>0?'Over':'Under'} the ${T(c.was)} ${wd}`;sh=day?`Day ${wd}`:`${c.s>0?'Over':'Under'} ${T(c.was)}`;xs=cap1(wd);l1=`The ${T(c.was)} ${wd}, ${lv(c.lv)}, broke`}
  const tw=(c.tw||[]).filter(k=>k<=m).length,gp=D.gap(c.a,e);if(tw)l1+=`. Turned ${tw===1?'once':tw===2?'twice':tw+' times'} more inside`;
  return {n:c.n,a:c.a,e,k:c.k,h,sh,xs:xs||sh,l1,l2:`${sn(p)} points, ${gp>e-c.a?'order flow not read':`${D.fw}${q>=0?'buyers':'sellers'} ${LT(q)}${gp?`, ${gp} min not read`:''}`}`,fo:D.oi[e]==null?'futures OI not read':`futures OI ${sn(x)}`,p,now:!nx};
}
// ---- the plan's signals. The word on each is the plan's (execute.py), fixed at the signal's close; what came after is read off the candles ----
const EXITW={STOP:'stopped',FLIP:'out on the opposite signal','TRAIL-VWAP':'out, close back through VWAP','TRAIL-SIGN':'out on an opposite signal','15:00':'flat at 15:00'};
function sigSt(g,m){
  const w=g.word,take=w==='TAKE',e=take&&g.end&&g.end.m<=m?g.end:null,hit=g.xm<=m,over=m>=FLAT,on=take&&!e&&!hit&&!over,lots=g.lots?`, ${g.lots} lots`:'';
  const say=take?`Your plan said take${g.grade?`, grade ${g.grade}${lots}`:''}.`:w==='SKIP'?`Your plan said skip${g.why?`: ${g.why}`:''}.`:w==='HOLD'?`Your plan held the open trade${g.why?`: ${g.why}`:''}.`:w==='IN TRADE'?'Your plan was already in a trade that way.':w==='PAPER'?`Your plan kept it on paper${g.why?`: ${g.why}`:''}.`:w==='DONE'?`Your plan had stood down${g.why?`: ${g.why}`:''}.`:'The plan gave no word on it.';
  const x0=g.ends?`ends the ${g.ends.side}, ${sn(g.ends.pts)}`:'';
  const tag=x0?x0+(take?`, take${lots}`:''):take?`take${lots}`:w==='SKIP'?'skip':w==='HOLD'?'hold, no flip':w==='IN TRADE'?'already in':w==='PAPER'?'paper':w==='DONE'?'stood down':'no plan word';
  const end=take?e?e.why==='15:00'?EXITW['15:00']:`${EXITW[e.why]||'out'} ${T(e.m)}`:hit?`stopped ${T(g.xm)}`:over?'flat at 15:00':null:hit?`stop traded ${T(g.xm)}`:null;
  const pts=e?e.pts:hit?-Math.abs(g.stop-g.px):null;
  const short=!end?'':take?e?(e.why==='STOP'?`stopped ${T(e.m)}`:e.why==='FLIP'?`flipped ${T(e.m)}`:e.why==='15:00'?'flat 15:00':`out ${T(e.m)}`):hit?end:'flat 15:00':end;
  return {on,short,plain:take?`take${lots}`:w==='SKIP'?'skip':w==='HOLD'?'hold, no flip':w==='IN TRADE'?'already in':w==='PAPER'?'paper':w==='DONE'?'stood down':'no plan word',live:!hit&&!e&&!over,take,tag,say,end,pts,hit,cell:take?short||`take${lots}`:hit?`stopped ${T(g.xm)}`:w==='SKIP'?'plan: skip':w==='HOLD'?'plan holds on':w==='IN TRADE'?'already in':w==='DONE'?'stood down':w==='PAPER'?'paper only':'no plan word',long:`${g.ends?`It ended the plan's ${g.ends.side} at ${sn(g.ends.pts)} points. `:''}${say}${end?` ${cap1(end)}${pts!=null&&take?`, ${sn(pts)} points`:''}.`:on?' The trade is open on the plan.':''}`}}
// an opened signal, in the shape of a mark: the plan's word first, then the facts it was given
const CHKS=(cs,vw)=>{const o=[];for(const c of cs){const g=/^(DEEP|TREND|LEG|F15)\s*(.*)$/.exec(c);if(!g)continue;const ok=/✓/.test(g[2]),q=/\?/.test(g[2]),z=/([\d.]+)/.exec(g[2]);
  if(g[1]==='DEEP')o.push(['Depth',z?`the extreme was ${z[1]} bands from VWAP`:'not read']);
  if(g[1]==='TREND')o.push(['VWAP',q?'not read: the bands were forming':vw!=null?`no touch for ${vw} min, the plan skips from 120`:ok?'touched in the last 2 hours':'not touched for 2 hours']);
  if(g[1]==='F15'&&(q||!ok))o.push(['First 15',q?'not read':'price held beyond the first 15 minutes']);if(g[1]==='LEG'&&!ok)o.push(['Other side','already paid 2R today'])}return o};
function sigMark(D,g,m){
  const z=sigSt(g,m),stopAt=Math.min(m,g.xm,g.end&&z.take?g.end.m:Infinity,FLAT);let best=0,worst=0;for(let j=g.k+1;j<=stopAt;j++){best=Math.max(best,g.s*((g.s<0?D.l[j]:D.h[j])-g.px));worst=Math.min(worst,g.s*((g.s<0?D.h[j]:D.l[j])-g.px))}
  const ck=CHKS(g.checks,g.vw),rows=[['Plan',`${cap1(z.tag)}${g.grade&&z.take?`, grade ${g.grade}`:''}${g.why?`: ${g.why}`:''}`],['Entry',`${f0(g.px)}f, the close of the ${T(g.m)} bar, known ${T(g.k+1)}`],['Stop',`${f0(g.stop)}f, ${nf(g.stop-g.px)} points away`]];
  if(g.xa!=null)rows.push(['The turn',g.xa===g.m?'the extreme was in this same candle':`the extreme was at ${T(g.xa)}, ${(g.m-g.xa)/3} candle${g.m-g.xa===3?'':'s'} earlier`]);
  rows.push(...ck);if(g.late)rows.push(['Filled in',g.at!=null?`later, written at ${T(Math.floor(g.at))}: it was not live`:`later: TapeMap started at ${T(D.startM)}`]);if(stopAt>g.k)rows.push(['After it',`best ${sn(best)}, worst ${sn(Math.max(worst,-Math.abs(g.stop-g.px)))} points${z.end?`, ${z.end}`:''}`]);
  return {id:g.id,t:'S',s:g.s,at:g.k,k:g.k,px:g.px,lvl:1,sig:0,head:`${g.side} signal, ${f0(g.px)}f`,size:z.end||(z.take?'your plan said take':`your plan: ${z.tag}`),after:'',tabs:[],rows,on:z.on,fix:z.take&&z.end?z.pts??g.s*(D.c[Math.min(m,FLAT)]-g.px):null,g,z,f:{}}}
// ---- every tab, one cell: what it says at minute m. t: 1 up, -1 down, 0 no side, 2 look here, null nothing to show. src: worked out for this page ----
function tabsAt(D,m){
  const o=[],add=(n,a,b,t,long,src)=>o.push({n,a,b,t,long,src}),px=D.c[m],last=(A,f)=>{let r=null;for(const x of A)if(f(x))r=x;return r};
  let r=last(D.dec,x=>x[0]<=m);
  if(!r&&m>=10)add('Read','not read','',null,'There was no day read at this minute.');
  else if(!r)add('Read','too early','',0,'The leg read needs closed 5-minute bars.');
  else if(r[1]!=='?'){const up=r[1][0]==='▲',c=(/(\d)\/7/.exec(r[1])||[])[1],st=/jaari ·/.test(r[1])?'running':/thak raha/.test(r[1])?'tiring':'mixed signs';add('Read',`leg ${up?'up':'down'}`,c?`${st}, ${c} of 7`:st,st==='running'?(up?1:-1):0,`The ${up?'up':'down'} leg is ${st}${c?`, ${c} of its 7 signs`:''}, read at ${T(r[0])}.`)}
  else{const e=/EFFORT ([\d.]+)×.*?(high|low) (\d\d:\d\d)/.exec(r[2]),hi=/mehenga/.test(r[2]),lo=/girega/.test(r[2]);e?add('Read',hi||lo?`${e[3]} ${e[2]}`:'leg not read',hi?'took many lots':lo?'took few lots':'effort normal',0,`The leg could not be read. The ${e[2]==='low'?'fall to the':'rise to the'} ${e[3]} ${e[2]} took ${e[1]}× the day's normal lots a point.`):add('Read','no read yet','',0,'The leg could not be read, and effort starts at 09:56.')}
  r=last(D.sides,x=>x[0]<=m);const w=x=>x==='ADD'?'adding':x==='COV'?'leaving':'quiet';
  if(m>=CHAIN&&(!r||m-r[0]>=5))add('Board','chain ended','15:30',null,D.noChL(m));
  else if(!r&&m>=10||r&&!r[1]&&D.sides.some(x=>x[0]<r[0]&&x[1]))add('Board','not read','',null,r?`The Board could not read the five minutes to ${T(r[0])}: the option chain was missing.`:'There was no Board read at this minute.');
  else if(!r||!r[1])add('Board','no scale yet','',0,'The Board has no normal to compare with this early.');else{const v=(r[1]==='COV'?1:r[1]==='ADD'?-1:0)+(r[2]==='ADD'?1:r[2]==='COV'?-1:0);add('Board',`calls ${w(r[1])}`,`puts ${w(r[2])}`,Math.sign(v),`Five minutes to ${T(r[0])}: call writers ${w(r[1])}, put writers ${w(r[2])}.`)}
  const s=D.vw[m]==null?0:D.sd[m]||0,u=s?(px-D.vw[m])/s:0,z=Math.abs(u)>=2?Math.sign(u):0,zp=D.vw[m]+(u>=0?2:-2)*s;
  const far=Math.abs(u)>3,zw=z>0?'sell':'buy';
  if(!s||m<10)add('Trade','no bands yet','',0,'VWAP bands need the first ten minutes.');else add('Trade',z?far?'beyond zone':`in ${zw} zone`:`${u>=0?'over':'under'} VWAP`,z?far?`${Math.abs(u).toFixed(1)} bands ${u>0?'up':'down'}`:`${nf(px-D.vw[m])} from VWAP`:`${nf(zp-px)} to ${u>=0?'sell':'buy'} zone`,z?2:0,`${nf(px-D.vw[m])} points ${u>=0?'over':'under'} VWAP ${nf(D.vw[m],1)}f, ${Math.abs(u).toFixed(1)} bands. ${u>=0?'Sell':'Buy'} zone is 2 to 3 bands out, from ${nf(zp,1)}f, on ${D.bands} bands.${D.bands==='1-minute'?' Your signals use 3-minute bands, which this file does not carry.':''}`);
  const n5=[],w5=Math.min(5,m+1),g5=D.gap(m-4,m),bk=[0,1,2,3,4].filter(k=>m-k>=0&&D.fs[m-k]==='B').length;for(let k=4;k<=m;k++)if(!D.gap(k-4,k))n5.push(Math.abs(sum(D.d,k-4,k)));const q=sum(D.d,m-4,m),f=n5.length&&!g5?Math.abs(q)/Math.max(D.fl.q5,med(n5)):0,fm=(e=>e?`The Flow tab marked ${e.kind} at ${T(e.m)}${e.px?`, ${f0(e.px)}f`:''}.`:D.x.flow?'The Flow tab marked nothing in the last 15 minutes.':`The Flow tab's own marks: ${(D.x.why||{}).flow||'not in this file'}.`)(last(D.x.flow||[],x=>x.m<=m&&m-x.m<=15));
  if(g5>=w5)add('Flow','not read',`${w5} min missing`,null,`No order flow was read in the last ${w5} minutes. ${fm}`);
  else add('Flow',m<4?'too early':`${q>=0?'buyers':'sellers'} ${nf(q)}`,m<4?'':g5?`${w5-g5} of ${w5} min read`:m<10?'no normal yet':`${f>=10?nf(f):f.toFixed(1)}× normal`,m>=10&&f>=1.5?Math.sign(q):0,`${D.flowOf||'Futures'}${D.flowOf?' futures, not '+D.idx+'\'s own':''}, last 5 minutes: ${LT(q)} net ${q>=0?'bought':'sold'}. ${g5?g5===1?'1 of these minutes had no order flow and is left out. ':`${g5} of these minutes had no order flow and are left out. `:''}${bk?`${bk} of them from the order book, Dext had not sent them yet. `:''}${fm}`);
  r=last(D.x.vpin||[],x=>x.m<=m);if(!r)add('VPIN',D.x.vpin&&D.x.vpin.length?'too early':(D.x.why||{}).vpinS||(D.live?'not read yet':'not in this file'),'',D.x.vpin&&D.x.vpin.length?0:null,`VPIN: ${(D.x.why||{}).vpin||(D.live?'not read yet':'this saved day does not carry it')}.`);else{const p=r.pct;add('VPIN',p>=.8?'high':p>=.65?'elevated':p<=.35?'calm':'normal',`${Math.round(p*100)}%, ${T(r.m)}`,p>=.8?2:0,`One-sided trading in futures, ranked against its own past: ${Math.round(p*100)}%. It says how one-sided, never which side.`)}
  r=D.oif[m]??null;if(!r)add('OI Flow',D.noCh(m),D.noCh(m)==='chain ended'?'15:30':'',null,D.noChL(m));else{const day=r[2]==null,c=day?r[0]:r[2],p=day?r[1]:r[3],g=p-c,own=D.fl===SMALL,dp=own?1:0,from=D.i0>0?`Since the first chain read, ${T(D.i0)}`:'Since the open';o.tag=day?(D.i0>0?`since ${T(D.i0)}`:'day'):'30 min';add('OI Flow',`puts ${sn(p,dp)} L`,`calls ${sn(c,dp)} L`,own||Math.abs(g)<10?0:Math.sign(g),`${day?from:'Last 30 minutes'}: puts ${sn(p,dp)} L, calls ${sn(c,dp)} L. ${from}, as the tab adds it: puts ${sn(r[1],dp)} L, calls ${sn(r[0],dp)} L.${own?` No size is set for ${D.idx} yet, so no side is shown.`:''}`,1)}
  // the newest push: its answer, or that it is still waiting for one
  // (a saved jarvis6-day file keeps only the answered ones: there a push is shown from its answer, never as waiting)
  r=last(D.push,x=>(D.page?x[1]:x[0])<=m&&m-x[0]<=15);if(!r)add('War','no strike hit',m<15?'so far':'in 15 minutes',0,`No push of futures at a strike ${m<15?'so far':'in the last 15 minutes'}.`);
  else{const cp=r[5]==='CE'?'calls':'puts',hit=`${nf(r[3])} ${D.fw}lots ${r[2]>0?'bought':'sold'} toward ${nf(r[4])}s in the 2 minutes to ${T(r[0])}`,known=r[1]<=m,by=r[8]==='KHAREEDAR';
    if(!known)add('War',`near ${nf(r[4])}`,m-r[0]<=5?'hit, waiting':'hit, no answer',0,`${hit}. ${m-r[0]<=5?'The option writers have not answered yet.':'No clear answer from the option writers.'}`);
    else if(r[6]==='NAHI')add('War',`near ${nf(r[4])}`,`no change, ${T(r[1])}`,0,`${hit}. By ${T(r[1])} the ${cp} there had not moved enough to call it.`);
    else{const cut=r[6]==='TOOT',th=r[6]==='PHANS';add('War',`near ${nf(r[4])}`,`${cp} ${r[7]==null?(cut?'cut':'added'):sn(r[7])}, ${T(r[1])}`,by&&!cut?0:cut||th?r[2]:-r[2],`${hit}. By ${T(r[10])} the ${cp} at that strike${r[9]?' and two on each side':''} had ${cut?'closed':'added'}${r[7]==null?'':` ${nf(r[7],1)} L`}${r[1]>r[10]+1?`, and it held at ${T(r[1])}`:''}${th?', and price went through':by&&!cut?', opened by option buyers, so not a defended wall':''}.`)}}
  r=D.spd[m];if(!r)add('Speed',m<5?'too early':D.seen[m]?'not read':D.noCh(m),!D.seen[m]&&D.noCh(m)==='chain ended'?'15:30':'',m<5?0:null,m<5?'Speed needs five minutes of option chain.':D.seen[m]?'Speed needs nine strikes read now and five minutes ago.':D.noChL(m));else{const [c,cf,p,pf]=r,L=p-c,d=Math.abs(L)<=cf+pf?0:Math.sign(L),mv=D.s[m]-D.s[m-5];add('Speed',d?`pushing ${d>0?'up':'down'}`:'level',D.sf[m]!=null||D.sf[m-5]!=null?'index stopped':Math.abs(mv)<10?'price is stuck':d?(Math.sign(mv)===d?'price agrees':'price disagrees'):`price ${mv>0?'up':'down'} ${nf(mv)}`,d,`A minute, nine strikes: calls ${sn(c,1)} L, puts ${sn(p,1)} L.`,1)}
  r=last(D.V,x=>x[0]<=m&&(x[1]||x[4])&&m-x[0]<=20);const vq=r?sum(D.d,r[0]-4,r[0]):0,vp=r?D.c[r[0]]-D.o[r[0]-4]:0,VB=D.V.filter(x=>x[0]<=m&&m-x[0]<=20),vn=VB.filter(x=>x[5]).length,vb=VB.length&&vn===VB.length;
  add('Validate',r?r[4]?`${r[4]>0?'buyers':'sellers'} pressing`:`${r[1]>0?'buyers':'sellers'} won`:m<34?'no normal yet':vb?'not read':'no clear fight',r?r[4]?`no result, ${T(r[0])}`:`5 min to ${T(r[0])}`:m<34?'':'in 20 minutes',r?r[1]:m>=34&&vb?null:0,r?`${nf(vq)} ${D.fw}lots net ${vq>0?'bought':'sold'} in the 5 minutes to ${T(r[0])}, ${r[3]||r[4]?'but':'and'} price went ${Math.abs(vp)<1?'nowhere':`${vp>0?'up':'down'} ${nf(vp)}`}${r[4]?': no result yet':''}.`:m<34?'It needs six closed 5-minute blocks first.':vb?'Order flow has minutes missing in every 5-minute block of the last 20 minutes.':`No 5 minutes stood out in the last 20.${vn?` ${vn} of the ${VB.length} blocks could not be judged: order flow was missing.`:''}`,1);
  // the plan's own word on the newest signal; a signal whose trade is still open stays, however old
  r=last(D.sig,x=>x.k<=m&&sigSt(x,m).on)||last(D.sig,x=>x.k<=m&&m-x.k<=30);const ar=last(D.arm,x=>x[0]<=m&&m-x[0]<=6);
  if(r&&!(ar&&!sigSt(r,m).on&&ar[0]>r.k)){const z=sigSt(r,m);add('Signals',`${r.side} ${T(r.m)}`,z.on&&m-r.k>3?`open, ${sn(r.s*(px-r.px))} pts`:z.cell,z.on||(z.live&&m-r.k<=30)?2:0,`${r.side} at ${f0(r.px)}f, stop ${f0(r.stop)}f. ${z.long}`)}
  else if(D.planWhy)add('Signals',D.flowOf||D.idx!=='NIFTY'?'NIFTY only':'not read','',null,`Your plan: ${D.planWhy}.`);
  else if(ar)add('Signals',`${ar[1]} armed`,`at ${T(ar[0])}`,2,`Your ${ar[1]==='SELL'?'sell':'buy'} zone was touched by ${T(ar[0])}. No signal yet.`);
  else if(D.live&&m>=D.c.length-2&&/^STAND DOWN/.test((D.plan||{}).line||''))add('Signals','stood down',`${(/(\d+) stops/.exec(D.plan.line)||[,'3'])[1]} stops today`,2,`Your plan has stood down: no more signals are taken today.`);
  else add('Signals','no signal',m<30?'so far':'in 30 minutes',0,`No signal from your plan ${m<30?'so far':'in the last 30 minutes'}.`);
  const AL=D.x.algo||null,al=(AL||[]).filter(x=>x[0]<=m&&x[1]>m),nm=x=>`${x[4]} ${x[3]}`;
  if(!AL)add('Algo',(D.x.why||{}).algoS||(D.live?'not read yet':'not in this file'),'',null,`Algo: ${(D.x.why||{}).algo||(D.live?'not read yet':'this saved day does not carry it')}.`);else add('Algo',(D.x.why||{}).algoOld?'not current':!al.length?'paper flat':al.every(x=>x[2]===al[0][2])?`paper ${al[0][2]>0?'long':'short'}`:'paper, mixed',(D.x.why||{}).algoOld?(D.x.why||{}).algoOldB:!al.length?'every line':al.length===1?nm(al[0]):al.every(x=>x[4]===al[0][4])?`${al[0][4]}, both`:[...new Set(al.map(x=>x[4]))].join(', '),(D.x.why||{}).algoOld?null:0,`${al.length?al.map(x=>`${nm(x)} ${x[2]>0?'long':'short'} from ${f0(x[5])}f since ${T(x[0])}`).join('. ')+'.':'No paper long or short is open.'} Paper only.${(D.x.why||{}).algoOld?` ${(D.x.why||{}).algoOld}.`:''}`);
  r=last(D.x.opt||[],x=>x.m<=m);if(!r)add('Options',D.x.opt&&D.x.opt.length?'too early':(D.x.why||{}).optS||(D.live?'not read yet':'not in this file'),'',D.x.opt&&D.x.opt.length?0:null,`Options: ${(D.x.why||{}).opt||(D.live?'not read yet':'this saved day does not carry it')}.`);else add('Options',r.word,`${r.near}, ${T(r.m)}`,m-r.m>9?0:r.lean,`Who trades the strikes near price, read at ${T(r.m)}: ${r.long}.`);
  return o;
}

const TONE={'1':{bg:'#effaf5',bd:'#bfe6d8',fg:'#0b7a5b'},'-1':{bg:'#fdf1f1',bd:'#f6c9cb',fg:'#c02a35'},'2':{bg:'#fdf3dc',bd:'#ecd9a8',fg:'#8a5a0c'},'0':{bg:'#fff',bd:'#e3e0d7',fg:INK},'null':{bg:'#f6f4ef',bd:'#d8d4c8',fg:MUT}};
const GROUPS=[['From futures',['Flow','VPIN','Validate','Trade']],['From the option chain, one source',['Board','OI Flow','War','Speed','Options']],['Your reads and plan',['Read','Signals','Algo']]];
function model(D,st,box){
  const {B,MO,C,WL,bs}=boot(D),PW=box.w,PH=box.h,DH=42,MW=box.mw,m=st.m,done=st.f>=1,bi=done?m:Math.max(0,m-1),pp=done?{x:D.c[m],hi:D.h[m],lo:D.l[m]}:st.pp||pathPx(D,m,st.f),px=pp.x,b=done?B[m]:(p0=>p0.evt&&p0.evt.k==='line'||!m?p0:{...B[m-1],evt:null})(B.part(m,pp)),basis=D.c[bi]-D.s[bi],spot=px-basis;
  const S=b.side||1,tr=st.trade&&st.trade.m<=m?st.trade:null,word=b.word,ly=st.lay;
  const all=marksAt(D,MO,bi),sgs=D.sig.filter(g=>g.k<=bi).map(g=>sigMark(D,g,bi)),sel=st.sel!=null?all.concat(sgs).find(x=>x.id===st.sel)||null:null,ch=C.filter(c=>c.k<=bi).map(c=>chapText(D,MO,C,c,bi)),chSel=st.chap?ch.find(c=>c.n===st.chap):null;
  const since=x=>x.fix!=null?x.fix:x.s*(px-x.px),dcol=v=>v>=0?UPT:DNT,zu=bi>=30&&D.sd[bi]&&D.vw[bi]!=null?(px-D.vw[bi])/D.sd[bi]:0,zn=zu>=2?1:zu<=-2?-1:0;
  const sec=done?59:Math.floor(st.f*60),clock=T(m)+':'+String(sec).padStart(2,'0');
  // ---- side panel: the word, or your trade
  const boxed=word==='DEAD'||word==='SIDEWAYS',back=word==='FALLING BACK'||word==='BOUNCING',wd0=tr?tr.side:back?-S:S,w=wall(D,bi,wd0,4,spot),w2=wall(D,bi,-wd0,4,spot);
  const off=b.side&&b.rxm!=null?Math.abs(px-(b.side>0?Math.max(D.h[b.rxm],b.rxm===m?pp.hi:0):b.rxm===m?pp.lo:D.l[b.rxm])):0;
  let P={},T1=null,tw='';
  const roomT=w?{v:`${nf(w.k)}s`,s:`${D.sf[bi]!=null?'about ':''}${nf(Math.abs(w.k-spot))} ${w.side>0?'above':'below'}, ${w.side>0?'calls':'puts'} ${w.oi}${w2&&!tr?`. ${w2.side>0?'Above':'Below'}: ${nf(w2.k)}s`:''}`}:{v:D.rd[bi]<0?'not read':'none near',s:D.rd[bi]<0?'no option chain yet':'no wall in four strikes'};
  let offer=null,farL=null;
  if(tr){
    T1=tradeRun(D,B,tr,bi);tw=T1.st;let ts=T1.since,ln=T1.line;const mv=done?null:tr.moves.filter(v=>v[0]===m&&v[2]!=null&&v[2]<=st.f).pop();
    if(!T1.hit&&tr.hit0&&tr.hit0[0]<=m){ln=tr.hit0[1];tw='LINE TRADED';ts=tr.hit0[0];T1.hit=ts;T1.offer=null}
    if(T1.hit&&tr.hit0&&tr.hitAt!=null&&ts===tr.hit0[0])ts=tr.hitAt;
    else if(!done&&!T1.hit&&mv){ln=mv[1];if(!mv[3]&&pathHit(D,m,mv[2],st.f,tr.side,ln)){tw='LINE TRADED';ts=m;T1.hit=m;T1.offer=null}}
    else if(!tr.srv&&!done&&!T1.hit&&ln!=null&&(m>(tr.at??tr.m)?(tr.side>0?pp.lo<=ln:pp.hi>=ln):m===tr.m&&pathHit(D,m,tr.f,st.f,tr.side,ln))){tw='LINE TRADED';ts=m;T1.hit=m;T1.offer=null}
    const hit=!!T1.hit,pts=hit?tr.side*(ln-tr.px):tr.side*(px-tr.px),need=roomFor(D,bi,px),away=ln==null?null:tr.side*(px-ln),bst=hit?T1.best:Math.max(0,T1.best,pts);T1.bst=bst;offer=!hit&&T1.offer!=null&&!mv&&tr.side*(px-T1.offer)>=need?T1.offer:null;
    if(!tr.srv&&!hit&&ln==null){const c=firstLine(D,bi,tr.side,px,b,pp);offer=c!=null&&tr.side*(tr.px-c)<=4*need?c:null;farL=c!=null&&offer==null?c:null}
    const tn=tw==='WITH YOU'?TONE[1]:tw==='TURNING'?TONE[2]:tw==='AGAINST YOU'?TONE[-1]:tw==='LINE TRADED'?{bg:INK,bd:INK,fg:'#fff'}:TONE[0];
    P={k:`YOUR TRADE, ${tr.side>0?'LONG':'SHORT'} FROM ${T(tr.at??tr.m)}`,v:tw,bg:tn.bg,fg:tn.fg,sub:tn.fg==='#fff'?'#fff':INK,s:hit?`at your line: ${sn(pts)} points, best was ${sn(bst)}`:`${sn(pts)} points, best ${sn(bst)}`,
      wk:'YOUR LINE',wv:ln==null?'not set':`${f0(ln)}f`,ws:hit?`traded at ${T(ts)}`:ln==null?(offer!=null?`can go to ${f0(offer)}f`:noLine(D,bi,tr.side,px,pp,farL,tr.px)):offer!=null?`${nf(away)} away, can move to ${f0(offer)}f`:away<=0?`price is through it by ${nf(away)}`:`${nf(away)} away`,wbad:!hit&&away!=null&&away<=0,ts,ln,pts,away,hit};
  }else{
    const u=word.endsWith('UP')||word==='BOUNCING',tn=word==='LINE'?{bg:INK,fg:'#fff'}:boxed||word==='OPENING'?TONE[0]:back?TONE[2]:u?TONE[1]:TONE[-1];
    const g3m=D.gap(bi-2,bi),xoff=nf(Math.abs(px-(b.ext??px))),flow=!b.side||S*b.d3>0?g3m>2?'order flow not read':`${D.fw}${b.d3>=0?'buyers':'sellers'} ${LT(b.d3)} in ${g3m?`${3-g3m} of 3`:'3'} min`:`${T(b.extm)} ${S>0?'high':'low'}, price ${xoff} ${S>0?'under':'over'} it`,ov=S>0?'BELOW':'OVER',h5=Math.max(...D.h.slice(0,5)),l5=Math.min(...D.l.slice(0,5));
    P={k:`NOW, SINCE ${T(b.since)} [I]`,v:word==='LINE'?'LINE TRADED':word,bg:tn.bg,fg:tn.fg,sub:tn.fg==='#fff'?'#fff':INK,s:word==='LINE'?`the ${b.trad.side>0?'up':'down'} move broke at ${f0(b.trad.lv)}f`:boxed?`${nf(b.box.hi-b.box.lo)}-point box`:back?`${nf(off)} ${S>0?'under':'over'} the ${T(b.rxm)} ${S>0?'high':'low'}`:flow,
      wk:boxed?'RANGE ENDS OVER':b.side?`WRONG ${ov}`:'WRONG IF',wv:boxed?`${f0(b.box.hi)}f`:b.side?`${f0(b.line)}f`:'not set',ws:boxed?`or under ${f0(b.box.lo)}f`:b.side?(n15=>Math.abs(px-b.line)>.004*px&&S*(n15-b.line)>10?`${nf(Math.abs(px-b.line))} away. 15-min ${S>0?'low':'high'}: ${f0(n15)}f`:`${nf(Math.abs(px-b.line))} away, ${b.lk}`)(S>0?Math.min(...D.l.slice(Math.max(0,bi-14),bi+1)):Math.max(...D.h.slice(Math.max(0,bi-14),bi+1))):m<5?'first five minutes':`waiting: ${f0(l5)}f to ${f0(h5)}f`};
  }
  P.rv=roomT.v;P.rs=roomT.s;const jw=D.words.filter(x=>x[0]<=bi).pop();P.tt=`[I] = inferred: this page's own read, new rules. The day read's word that minute: ${jw?jw[1]:'none'}.`;
  // ---- what the tabs say, now or at the minute you opened
  const tm=sel?Math.min(bi,sel.k):chSel&&!chSel.now?Math.min(bi,chSel.k):bi,tabs=tabsAt(D,tm),strip=GROUPS.map(([g,ns])=>({g:(D.flowOf&&g==='From futures'?`From ${D.flowOf} futures`:g)+(sel||chSel?`, at ${T(tm)}`:''),gc:sel||chSel?ORT:MUT,fx:ns.length,c:ns.map(n=>{const t=tabs.find(x=>x.n===n),k=TONE[String(t.t)];return {...t,tag:n==='OI Flow'?tabs.tag||'':'',bg:k.bg,bd:k.bd,fg:k.fg,st:t.t==null?'dashed':'solid',ar:t.t===1?'▲':t.t===-1?'▼':'',title:`${n}: ${t.long}${t.src?' Worked out on this page from the same frame.':''}`,ub:t.src?MUT:'transparent'}})}));
  // ---- the chart
  const day=st.v===0&&m>=90,NB=day?Math.floor(m/3)+1:st.v===0?Math.max(45,m+1):st.v===1?90:45,slot=PW/(NB*1.17),ms=day?slot/3:slot,i0=st.v===0?0:Math.max(0,m-NB+1),X=i=>(i-i0+.5)*ms,CX=i=>day?(Math.floor(i/3)*3+1.5-i0)*ms:X(i);
  let bars=[];for(let i=i0;i<=m;i++){const lv=i===m&&!done,x={i,o:D.o[i],h:lv?pp.hi:D.h[i],l:lv?pp.lo:D.l[i],c:lv?px:D.c[i],d:lv?0:D.d[i]};if(day){const g=Math.floor(i/3),y=bars[bars.length-1];if(y&&y.g===g){y.h=Math.max(y.h,x.h);y.l=Math.min(y.l,x.l);y.c=x.c;y.d+=x.d}else bars.push({...x,g})}else bars.push(x)}
  const holes=[];for(let i=i0;i<=bi;i++)if(D.hole[i]){const z=holes[holes.length-1];if(z&&z.b===i-1)z.b=i;else holes.push({a:i,b:i})}
  if(!day)bars=bars.filter(x=>!D.hole[x.i]||x.i===m);
  let hi=Math.max(...bars.map(x=>x.h)),lo=Math.min(...bars.map(x=>x.l));const sp=Math.max(.002*px,hi-lo),ln=tr?P.ln:boxed?null:b.side?b.line:null,wn=WL[1][bi],wd=WL[-1][bi];
  for(const v of [ln,ly.walls?wn&&wn.y:null,ly.walls?wd&&wd.y:null])if(v!=null){if(v>hi&&v-hi<sp*.3)hi=v;if(v<lo&&lo-v<sp*.3)lo=v}
  const pad=Math.max(.002*px,hi-lo)*.09;hi+=pad;lo-=pad;const Y=p=>6+(hi-p)/(hi-lo)*(PH-12),inY=p=>p<=hi&&p>=lo,cl=y=>Math.max(-3,Math.min(PH+3,y));
  const bw=Math.max(1.4,slot*.68),xr=CX(m),G={cu:'',cd:'',wu:'',wd:''};
  for(const x of bars){const cx=CX(x.i),u=x.c>=x.o,y0=Y(Math.max(x.o,x.c)),y1=Math.max(y0+1.1,Y(Math.min(x.o,x.c)));G[u?'cu':'cd']+=`M${R(cx-bw/2)} ${R(y0)}h${R(bw)}V${R(y1)}h${R(-bw)}z`;G[u?'wu':'wd']+=`M${R(cx)} ${R(Y(x.h))}V${R(Y(x.l))}`}
  // VWAP and your zones
  let vw='',za='',zb='',zc='',zd='',b1='';for(let i=Math.max(i0,10);i<=bi;i++){if(D.vw[i]==null||(D.bands==='3-minute'&&i%3!==2&&i!==bi))continue;const v=D.vw[i],s=D.sd[i]||0,x=R(X(i)),j=za?'L':'M',y=k=>R(cl(Y(v+k*s)));vw+=j+x+' '+y(0);za+=j+x+' '+y(2);zb=`L${x} ${y(3)}`+zb;zc+=j+x+' '+y(-2);zd=`L${x} ${y(-3)}`+zd}
  // the walls ride the chart minute by minute
  const WP={u:'',ul:'',d:'',dl:''};if(ly.walls)for(const [sd,k] of [[1,'u'],[-1,'d']]){let p=null;for(let i=i0;i<=bi;i++){const a=WL[sd][i];if(!a||!inY(a.y)){p=null;continue}const q=k+(a.st==='closing'?'l':'');WP[q]+=`${p&&p.k===a.k&&p.q===q?'L':(p&&p.k===a.k?`M${R(X(i-1))} ${R(Y(p.y))}L`:'M')}${R(X(i))} ${R(Y(a.y))}`;p={k:a.k,q,y:a.y}}}
  // SENSEX and BANKNIFTY, by percent from their own open, on NIFTY's scale
  const IX=[[D.pn[0],D.bn,'#d9861a'],[D.pn[1],D.sx,'#7c3aed']].map(([n,a,c])=>{const bs0=Math.max(1,i0),z=a[bs0],zp=D.c[bs0];let p='',e=null;for(let i=i0;i<=bi;i+=day?3:1)if(a[i]!=null&&z&&i>=1){const v=zp*a[i]/z;p+=(p?'L':'M')+R(CX(i))+' '+R(cl(Y(v)));e=v}return {n,p,c,e}});
  // price scale, writers by strike
  const stp=[10,20,25,50,100,200,500].find(s=>(hi-lo)/s<=Math.max(4,PH/44))||1000,axis=[];let grid='';for(let p=Math.ceil(lo/stp)*stp;p<hi;p+=stp){const y=Y(p);if(y<8||y>PH-8)continue;grid+=`M0 ${R(y)}H${PW}`;if(Math.abs(y-Y(px))>16)axis.push({y:Math.round(y-7),t:nf(p)})}
  let ceP='',peP='',gh='';const pb=Math.max(0,bi-15),lad=[],mx=Math.max(1e-6,...[...D.ce,...D.pe].flatMap(a=>[a[bi]||0,a[pb]||0]));let lyy=-99;
  for(let k=D.ks.length-1;k>=0;k--){const y=Y(D.ks[k]+basis),hot=(wn&&wn.k===D.ks[k])||(wd&&wd.k===D.ks[k]);if(y<12||y>PH-12)continue;if(y-lyy<27||D.rd[bi]<0)continue;lyy=y;const c=D.ce[k][bi],p=D.pe[k][bi],ww=v=>Math.min(35,v/mx*33);ceP+=`M46 ${R(y-9)}h${R(ww(c))}v8h${R(-ww(c))}z`;peP+=`M46 ${R(y+1)}h${R(ww(p))}v8h${R(-ww(p))}z`;gh+=`M${R(46+ww(D.ce[k][pb]))} ${R(y-10)}v10M${R(46+ww(D.pe[k][pb]))} ${R(y)}v10`;lad.push({y:Math.round(y-7),k:nf(D.ks[k])+'s',cy:Math.round(y-12),py:Math.round(y-1),c:c==null?'–':nf(c,mx<20?1:0),p:p==null?'–':nf(p,mx<20?1:0),cx:Math.round(49+ww(Math.max(c,D.ce[k][pb]))),px:Math.round(49+ww(Math.max(p,D.pe[k][pb]))),w:hot?700:500})}
  // labels: nothing may sit on a candle or on another label
  const used=[],free=(x,y,w,h,soft)=>x>=2&&x+w<=PW-2&&y>=2&&y+h<=PH-2&&!used.some(u=>x<u.x+u.w+4&&u.x<x+w+4&&y<u.y+u.h+3&&u.y<y+h+3)&&(soft||!bars.some(b=>{const c=CX(b.i);return c+bw/2>x-3&&c-bw/2<x+w+3&&Y(b.h)<y+h+3&&Y(b.l)>y-3}));
  const near=(ax,ay,w,h,up)=>{const o=[];for(const d of [14,26,40,56,74,94,116,140,168,200])for(const s of up?[-1,1]:[1,-1])for(const dx of [-w/2,-w*.15,-w*.85,10,-w-10,-w*1.3,w*.3,w*.7,-w*1.8]){const x=ax+dx,y=s<0?ay-d-h:ay+d;o.push({x,y,q:d+Math.abs(x+w/2-ax)*.35+(s===(up?-1:1)?0:12)})}for(const dy of [-h/2,-h,0])for(const dx of [16,28,-w-16,-w-28])o.push({x:ax+dx,y:ay+dy,q:18+Math.abs(dy+h/2)*.3});return o.sort((a,b)=>a.q-b.q)};
  const cross=(ax,ay,x,y,w,h)=>{const ex=Math.max(x,Math.min(x+w,ax)),ey=Math.max(y,Math.min(y+h,ay));let n=0;for(const b of bars){const c=CX(b.i);if(Math.abs(c-ax)<bw||c<Math.min(ax,ex)||c>Math.max(ax,ex)||Math.abs(ex-ax)<1)continue;const yy=ay+(ey-ay)*(c-ax)/(ex-ax);if(yy>=Y(b.h)-1&&yy<=Y(b.l)+1)n++}return n};
  const best=(ax,ay,w,h,up,lim)=>{let bc=null,bq=1e9;for(const z of near(ax,ay,w,h,up)){if(z.q>=bq)break;if(!free(z.x,z.y,w,h))continue;const q=z.q+30*cross(ax,ay,z.x,z.y,w,h);if(q<bq){bq=q;bc=z}}return bq<=lim?bc:null};
  // live price tag column is kept free in front of the last candle
  used.push({x:xr-4,y:Y(px)-9,w:18,h:18});
  let mk=[],lead='',lines=[],small=[];const tri=[],labs=[];let miss=0;
  const show=all.filter(x=>x.at>=i0&&((sel&&x.id===sel.id)||((x.t==='W'?ly.writers:ly.money)&&(!day||(x.lvl>1&&x.s)||(bi-x.at<=12&&x.t!=='P'))))),col=s=>s>0?CU:s<0?CD:GR,ctx=s=>s>0?UPT:s<0?DNT:'#5a606b';
  const rad=x=>x.t==='P'||x.t==='S'?4.2:x.t==='W'?(x.lvl===3?8:x.lvl===2?6:4.2):Math.min(16,2.6+Math.sqrt(x.lots)/7);
  const anc=x=>{const c=CX(x.at),bar=bars.find(b=>CX(b.i)===c)||bars[bars.length-1];return {x:c,y:Y(Math.max(bar.l,Math.min(bar.h,x.px))),t:Y(bar.h),b:Y(bar.l)}};
  for(const x of show.slice().sort((p,q)=>q.lvl-p.lvl)){const a=anc(x),r=rad(x),on=sel&&sel.id===x.id,big=x.lvl>1||on;mk.push({id:x.id,x:R(a.x),y:R(a.y),r:R(r),col:col(x.s),sq:x.t==='W',ci:x.t==='F'||x.t==='B',dm:x.t==='P',dp:`M${R(a.x)} ${R(a.y-r-1)}l${R(r+1)} ${R(r+1)}l${R(-r-1)} ${R(r+1)}l${R(-r-1)} ${R(-r-1)}z`,fo:x.t==='B'?0:x.lvl===3?.24:x.lvl===2?.3:.5,sw:on?3:big?2:1.2,sx:R(a.x-r),sy:R(a.y-r),sd:R(2*r),hx:R(a.x-bw/2-2.5),hy:R(a.t-4),hh:R(a.b-a.t+8),hw:R(bw+5),ho:big&&x.s&&x.t!=='B'?.2:0,title:`${T(x.at)} ${x.head}, ${x.size}`,z:Math.round(R(r*10)),bs:Math.round(Math.max(20,2*r+4)),bm:-Math.round(Math.max(20,2*r+4)/2)});used.push({x:a.x-r,y:a.y-r,w:2*r,h:2*r,m:1})}
  const put=(cs,t,c,o={})=>{const w=t.length*(o.k??5.9)+10;for(const [x,y] of cs)if(free(x,y,w,15)){used.push({x,y,w,h:15});small.push({x:Math.round(x),y:Math.round(y),t,c,b:o.b??600,bg:o.bg??'rgba(255,255,255,.85)',bd:o.bd??'0'});return {x,y,w}}return null};
  // names at the right edge, next to the price they belong to
  const pin=(y,t,c,o={})=>{const w=t.length*(o.k??5.9)+10,cs=[];for(const d of [0,-14,14,-28,28,-42,42])cs.push([PW-w-3,Math.max(3,Math.min(PH-18,y-8+d))]);return put(cs,t,c,o)};
  const lvlN=D.idx==='NIFTY'?5:.0002*px;
  const label=(x,open,lim)=>{const a=anc(x),r=rad(x),one=x.tabs.length<2,nw=x.t==='S'?(x.on||x.fix!=null?sn(since(x)):''):x.s&&bi>=x.at+3?sn(px-x.px):'',vd=x.t==='S'?'':!x.s||!nw?x.after:Math.abs(since(x))<lvlN?'price about level':since(x)>0?'price went with it':'price went against it',sub=open?`${cap1(x.size)}${vd?', '+vd:''}`:`${x.size}${vd?', '+vd:''}`;
    const rows=open?x.rows.map(([k,t])=>({k,t})):[],pills=open||one?[]:x.tabs.map(t=>({t})),W0=Math.max(x.head.length*7+48+(nw?nw.length*7.4+14:0),sub.length*5.9+4,pills.reduce((s,p)=>s+p.t.length*6+15,0),open?Math.max(...rows.map(r=>r.t.length*5.95+72)):0)+22,h=open?41+rows.length*18:pills.length?56:39,w=Math.min(W0,open?420:280);
    let c=best(a.x,a.y,w,h,x.s<0,lim);if(!c&&open){let bq=1e9;for(let gx=4;gx+w<=PW-4;gx+=24)for(let gy=4;gy+h<=PH-4;gy+=16){let q=Math.hypot(Math.max(gx-a.x,0,a.x-gx-w),Math.max(gy-a.y,0,a.y-gy-h))*.12;if(a.x+r>gx&&a.x-r<gx+w&&a.y+r>gy&&a.y-r<gy+h)q+=200;for(const b of bars){const cx=CX(b.i);if(cx+bw/2>gx&&cx-bw/2<gx+w&&Y(b.h)<gy+h&&Y(b.l)>gy)q+=6}for(const u of used)if(!(u.m&&u.w<14&&day)&&gx<u.x+u.w&&u.x<gx+w&&gy<u.y+u.h&&u.y<gy+h)q+=60;if(q<bq){bq=q;c={x:gx,y:gy}}}}if(!c){miss++;return false}
    used.push({x:c.x,y:c.y,w,h});const nx=Math.max(c.x+6,Math.min(c.x+w-6,a.x)),ny=a.y<c.y?c.y:a.y>c.y+h?c.y+h:Math.max(c.y+6,Math.min(c.y+h-6,a.y)),ex=ny===c.y||ny===c.y+h?nx:a.x<c.x?c.x:c.x+w,L=Math.hypot(ex-a.x,ny-a.y)||1;if(L>r)lead+=`M${R(a.x+(ex-a.x)/L*r)} ${R(a.y+(ny-a.y)/L*r)}L${R(ex)} ${R(ny)}`;
    const v=nw?since(x):0,tn=!nw||Math.abs(v)<MO.n3[bi]?TONE[0]:v>0?TONE[x.s]:TONE[2];
    labs.push({id:x.id,x:Math.round(c.x),y:Math.round(c.y),w:Math.round(w),h:Math.round(h),t:T(x.t==='S'?x.g.m:x.at),head:x.head,nw,s:x.s,sig:x.t==='S',nc:(x.t==='S'?v:px-x.px)>=0?UPT:DNT,sub,pills,rows,open,col:col(x.s),bg:open?'#fff':tn.bg,bd:open?ORB:tn.bd,hc:ctx(x.s),zi:open?5:2,d:L});return true};
  // the opened card is placed first, so nothing else ends up under it
  if(sel&&sel.at>=i0)label(sel,true,400);
  const over=sel&&sel.t==='S'?'sig':'';
  // the price where the biggest futures hit went in, carried to now
  const BM=all.filter(x=>x.t==='F'&&!D.flowOf&&!x.f.run&&x.lots>=D.fl.bm).sort((a,c)=>c.lots-a.lots)[0];
  let bmTag=null;if(BM&&ly.money&&BM.at>=i0&&bi>BM.at&&inY(BM.px)){const y=Y(BM.px),d=px-BM.px;lines.push({p:`M${R(CX(BM.at))} ${R(y)}H${PW}`,c:col(BM.s)});const t=`${T(BM.at)}, ${nf(BM.lots)} ${BM.s>0?'bought':'sold'}: price ${Math.abs(d)<1?'level':`${nf(d)} ${d>0?'above':'below'}`}`,w=t.length*6.1+10,cs=[];for(const X0 of [PW-w-3,PW-w-60,CX(BM.at)+26])for(const yy of [y-18,y+3,y-34,y+19])cs.push([X0,yy]);bmTag=put(cs,t,dcol(d),{k:6.1,b:700,bg:'rgba(255,255,255,.92)'})}
  // your line, or where the read is wrong
  // the wall named beside the chart, when it is off the chart: said at the edge it lies beyond
  if(ly.walls&&w){const wy=w.k+basis;if(!inY(wy)){const t=`${wy>hi?'↑':'↓'} ${nf(w.k)}s ${w.side>0?'calls':'puts'}, ${nf(Math.abs(w.k-spot))} ${w.side>0?'above':'below'}`,wd=t.length*6+10,y=wy>hi?3:PH-19;put([[PW-wd-3,y],[PW-wd-3,wy>hi?20:PH-36],[PW*.55,y],[PW*.35,y],[6,y]],t,w.side>0?DNT:UPT,{bg:'rgba(255,255,255,.92)'})}}
  let lnP='',lnD='6 4',lnW=1.6;if(ln!=null){const t=tr?`${tr.srv?"TapeMap's stop":'your line'} ${f0(ln)}f${P.hit?', traded':''}`:`wrong ${S>0?'below':'over'} ${f0(ln)}f`,o={k:6.2,b:700,bg:'rgba(255,255,255,.92)'},w=t.length*6.2+10;if(inY(ln)){const y=Y(ln);lnP=`M0 ${R(y)}H${PW}`;if(tr){lnD='';lnW=2.2}const cs=[];for(const X0 of [PW-w-3,6,PW*.45,PW*.62,PW*.25])for(const yy of [y-17,y+3])cs.push([X0,yy]);put(cs,t,INK,o)}else{const y=ln>hi?4:PH-20,t2=`${t}, ${nf(Math.abs(px-ln))} away`;put([[PW-t2.length*6.2-13,y],[6,y],[PW*.3,y]],t2,INK,o)}}
  let enP='';if(tr&&tr.m>=i0){const x=CX(tr.m),y=Y(tr.px),t=tr.srv?`${tr.name.toLowerCase().replace(/\b(ce|pe)\b/,x=>x.toUpperCase())}, future at ${f0(tr.px)}f`:`you ${tr.side>0?'bought':'sold'} ${f0(tr.px)}f`;enP=`M${R(x-5)} ${R(y+(tr.side>0?6:-6))}h10l-5 ${tr.side>0?-9:9}z`;put(near(x,y,t.length*6.1+10,15,tr.side<0).map(c=>[c.x,c.y]),t,'#6d28d9',{k:6.1,b:700,bg:'#f3eefe'})}
  if(ly.walls)for(const [a,sd] of [[wn,1],[wd,-1]])if(a&&inY(a.y))pin(Y(a.y),`${nf(a.k)}s ${sd>0?'calls':'puts'}`,sd>0?DNT:UPT);
  if(ly.index)for(const x of IX)if(x.e!=null&&inY(x.e))pin(Y(x.e),x.n,x.c,{k:7});
  if(ly.zones&&bi>10&&D.vw[bi]!=null&&inY(D.vw[bi]))pin(Y(D.vw[bi]),'VWAP',MUT,{k:8.6});
  // your plan's signals: filled = the plan said take, hollow = it did not, grey = over. The time is the plan's own name for it (the 3-minute bar)
  let tl='',stP='';const sgT=[];if(ly.zones)for(const g of D.sig)if(g.k<=bi&&(day?g.m:g.k)>=i0){const z=sigSt(g,bi),x=CX(day?g.m:g.k),bar=bars.find(b=>CX(b.i)===x)||bars[bars.length-1],up=g.s<0,y=up?Y(bar.h)-5:Y(bar.l)+5,done1=!!z.end;
    tri.push({id:g.id,x:Math.round(x),y:Math.round(y-(up?4:-4)),p:`M${R(x-5.5)} ${R(y-(up?9:-9))}h11l-5.5 ${up?9:-9}z`,f:z.take?(done1?'#c9c4b6':'#d9a441'):'#fff',c:done1?GR:'#b57a12',t:`${T(g.m)} ${g.side} ${f0(g.px)}f, ${z.tag}${z.end?', '+z.end:''}`});
    if(z.on&&inY(g.stop)){stP+=`M${R(x)} ${R(Y(g.stop))}H${PW}`;const t=`plan stop ${f0(g.stop)}f`,wd=t.length*6+10;put([[PW-wd-3,Y(g.stop)-17],[PW-wd-3,Y(g.stop)+3],[Math.max(4,x-wd-8),Y(g.stop)-7]],t,'#8a5a0c',{k:6})}
    const em=z.take&&g.end?Math.min(g.end.m,g.xm):g.xm;if(!(sel&&sel.id===g.id)&&(done1?bi-Math.min(em,FLAT)<=12:z.on||bi-g.k<=45))sgT.push({x,y:y-(up?9:-9),up,out:done1,t:`${T(g.m)} ${g.side}, ${z.end||z.tag}`})}
  for(const g of sgT.reverse()){const c=put(near(g.x,g.y,g.t.length*6+10,15,g.up).filter(c=>c.q<120).map(c=>[c.x,c.y]),g.t,g.out?'#5a606b':'#8a5a0c',{k:6,bg:'#fff',bd:`1px dashed ${g.out?'#b9b3a0':'#d9a441'}`});if(c){const nx=Math.max(c.x+4,Math.min(c.x+c.w-4,g.x)),ny=g.y<c.y?c.y:g.y>c.y+17?c.y+17:g.y;tl+=`M${R(g.x)} ${R(g.y)}L${R(g.y>=c.y&&g.y<=c.y+17?(g.x<c.x?c.x:c.x+c.w):nx)} ${R(ny)}`}}
  // your own lines, zones and watches (drawn by command or by voice)
  let myP='';const myZ=[];for(const u of (st.mine||{}).lines||[])if(inY(u.v)){myP+=`M0 ${R(Y(u.v))}H${PW}`;const wd=u.t.length*6+10;put([[4,Y(u.v)-17],[4,Y(u.v)+3],[PW-wd-3,Y(u.v)-17]],u.t,'#6d28d9',{k:6})}
  for(const u of (st.mine||{}).zones||[])if(inY(u.a)||inY(u.b)){const y0=cl(Y(u.b)),y1=cl(Y(u.a));myZ.push({y:R(y0),h:R(Math.max(2,y1-y0))});put([[4,y0+2],[4,y0-17]],u.t,'#6d28d9',{k:6})}
  // full labels, three at most: the newest, the biggest futures hit, and the biggest of the last hour
  const nm=show.filter(x=>x.t!=='P'&&x.t!=='B'&&x.s&&!(sel&&x.id===sel.id)&&!(bmTag&&BM&&x.id===BM.id&&bi-x.at>12)),byT=nm.slice().sort((a,c)=>c.at-a.at||c.sig-a.sig),newest=byT.find(x=>bi-x.at<=60),hr=nm.filter(x=>bi-x.at<=60).sort((a,c)=>c.sig-a.sig),q=[newest,nm.find(x=>BM&&x.id===BM.id),...hr.filter(x=>x.lvl>1&&x.s)].filter((x,i,a)=>x&&a.findIndex(y=>y&&y.id===x.id)===i),MXL=sel&&sel.at>=i0?2:3;
  for(const x of q){if(labs.length>=MXL)break;label(x,false,x===newest?200:day?115:130)}
  // the other big marks keep only their time
  for(const x of show.slice().sort((a,c)=>c.sig-a.sig))if(x.lvl>1&&!labs.some(l=>l.id===x.id)){const a=anc(x),k=rad(x);put([[a.x-19,a.y-k-17],[a.x-19,a.y+k+2],[a.x+k+4,a.y-7],[a.x-k-43,a.y-7],[a.x-19,a.t-20],[a.x-19,a.b+6]],T(x.at),ctx(x.s))}
  if(ly.zones&&bi>10)for(const [k,n] of [[1,'sell zone'],[-1,'buy zone']]){const cs=[];for(const f of [.97,.8,.6,.4,.2]){const i=Math.max(10,Math.round(i0+(bi-i0)*f)),yy=D.vw[i]==null?-99:Y(D.vw[i]+k*2.5*(D.sd[i]||0))-7;cs.push([Math.min(X(i),PW-70),yy])}put(cs,`your ${n}${D.bands==='1-minute'?', 1-min bands':''}`,k>0?'#b4515a':'#3b8f76',{bg:'rgba(255,255,255,.8)'})}
  if(ly.zones)for(const [n,v] of D.lv)if(inY(v)&&Math.abs(v-px)<.01*px)put([[4,Y(v)-7]],`${n} ${f0(v)}f`,'#8b8674',{b:500});
  const lvP=ly.zones?D.lv.filter(x=>inY(x[1])).map(x=>`M0 ${R(Y(x[1]))}H${PW}`).join(''):'';
  // buyers and sellers a minute
  let fu='',fd='';const cap=Math.max(D.fl.q,bars.map(x=>Math.abs(x.d)).sort((a,c)=>a-c)[Math.floor(bars.length*.93)]||D.fl.q),mid=DH/2;for(const x of bars){const h=Math.min(1,Math.abs(x.d)/cap)*(DH/2-1),cx=CX(x.i);if(h<.3)continue;const p=`M${R(cx-bw/2)} ${R(mid)}h${R(bw)}v${R(x.d>0?-h:h)}h${R(-bw)}z`;x.d>0?fu+=p:fd+=p}
  const cts=[];for(const x of show.filter(x=>x.t==='F'&&x.lvl===3).sort((a,c)=>c.lots-a.lots)){const X1=Math.round(CX(x.at)+bw/2+3);if(!cts.some(y=>Math.abs(y.x-X1)<44))cts.push({x:X1,t:nf(x.lots),c:ctx(x.s)})}
  const tks=[],ts=day?(NB>90?60:30):st.v===1?15:10;for(let i=i0;i<=m;i++)if((555+i)%ts===0&&X(i)>16&&X(i)<PW-16)tks.push({x:Math.round(X(i)-15),t:T(i)});
  // the story lane, over the candles it belongs to
  const lane=ly.story?ch.filter(c=>c.e>=i0).map(c=>{const x0=Math.max(0,X(Math.max(i0,c.a))-ms/2),x1=c.now?Math.min(PW,Math.max(xr+slot,x0+22)+(PW-xr-slot)*.96):X(c.e)+ms/2,w=x1-x0,tt=[c.h,c.sh,c.xs].find(z=>wrap(z,w-36)<=2)||'';return {n:c.n,x:Math.round(x0),w:Math.round(w)-2,t:tt,bg:c.now?'#fbeee8':st.chap===c.n?'#fff':'#f6f4ef',bd:st.chap===c.n||c.now?ORB:'#e3e0d7',title:`${T(c.a)} ${c.h}. ${c.l1}. ${c.l2}.`}}).filter(c=>c.w>=22):[];
  let sepP='';if(ly.story)for(const c of ch)if(c.a>i0)sepP+=`M${R(X(c.a)-ms/2)} 0V${PH}`;
  const shade=chSel&&chSel.e>=i0?{x:R(Math.max(0,X(Math.max(i0,chSel.a))-ms/2)),w:R(Math.max(2,X(chSel.e)-X(Math.max(i0,chSel.a))+ms))}:null;
  // ---- the day map
  const mh=34,mX=i=>8+i/LAST*(MW-16),dh=Math.max(...D.h.slice(0,bi+1)),dl=Math.min(...D.l.slice(0,bi+1)),mY=p=>5+(dh-p)/Math.max(.0024*px,dh-dl)*(mh-10);let mp='';for(let i=0;i<=bi;i+=2)mp+=(mp?'L':'M')+R(mX(i))+' '+R(mY(D.c[i]));mp+='L'+R(mX(m))+' '+R(mY(px));
  const mdots=all.filter(x=>x.lvl>1).map(x=>({x:R(mX(x.at)),y:R(mY(x.px)),r:x.lvl===3?5:3.4,c:col(x.s)})),mch=ch.map(c=>({n:c.n,x:Math.round(mX(c.a)-7)})),mt=(MW<620?[0,105,225,345]:[0,45,105,165,225,285,345]).map(i=>({x:Math.round(mX(i)-(i?14:2)),t:T(i)}));
  // ---- lists for the side panel
  const chapters=ch.slice().reverse().map(c=>({...c,t:c.now?`${T(c.a)} to now`:`${T(c.a)} to ${T(c.e)}`,bg:c.now?'#fbeee8':chSel&&chSel.n===c.n?'#f6f4ef':'#fff',nb:c.now||(chSel&&chSel.n===c.n)?ORB:'#fff',nf:c.now||(chSel&&chSel.n===c.n)?'#fff':ORT}));
  const smaller=all.filter(x=>x.lvl===1&&x.t!=='P').length,money=all.filter(x=>x.lvl>1).sort((a,c)=>c.at-a.at).map(x=>{const d=since(x),nw0=bi-x.at<3;return {id:x.id,t:T(x.at),head:x.head,col:col(x.s),rd:x.t==='W'?'2px':'9px',px:x.t==='B'?`at ${f0(x.px)}f, logged ${T(x.k)}`:D.flowOf&&x.t==='F'?`${D.flowOf}'s own flow`:`near ${f0(x.px)}f`,d:!x.s?'':nw0?'new':sn(px-x.px),w:!x.s?'no side':nw0?'':Math.abs(d)<lvlN?'level':d>0?'with it':'against it',dc:!x.s||nw0?MUT:dcol(px-x.px),bg:sel&&sel.id===x.id?'#fbeee8':'#fff'}});
  // ---- what Jarvis says
  const raw0=roomFor(D,bi,px);
  const lastM=all.filter(x=>x.t!=='P'&&x.t!=='B'&&x.s&&bi-x.at<=(x.lvl===3?8:3)).sort((a,c)=>c.at-a.at||c.sig-a.sig).reduce((p,x)=>!p?x:x.s===p.s&&x.lvl>p.lvl?x:p,null),lastS=D.sig.filter(g=>g.k<=bi&&bi-g.k<=4&&!sigSt(g,bi).end).pop(),lastX=D.sig.filter(g=>{const z=sigSt(g,bi);return z.take&&z.end&&!/^flat at 15:00/.test(z.end)&&bi-(g.end?Math.min(g.end.m,g.xm):g.xm)<=3}).pop();
  const their=d=>Math.abs(d)<1?'price is level with it':`price has gone ${nf(d)} ${d>0?'with it':'against it'}`;
  const bmT=BM?`${T(BM.at)} was the biggest: ${nf(BM.lots)} lots ${BM.s>0?'bought':'sold'} near ${f0(BM.px)}f, and ${their(since(BM))} since.`:D.flowOf?`The futures flow here is ${D.flowOf}'s, so no ${D.idx} price is tied to it.`:'No futures minute has stood out yet.';
  const wrongT=tr&&tr.srv?(tr.unread?"TapeMap's stop is not read.":P.ln==null?"TapeMap has no stop for it yet.":P.away<=0?`Price is through TapeMap's stop ${f0(P.ln)}f by ${nf(P.away)}.`:`TapeMap's stop is ${f0(P.ln)}f, ${nf(P.away)} away.`):tr?(P.hit?`Your line ${f0(P.ln)}f traded at ${T(P.ts)}.`:P.ln==null?(offer!=null?`No line yet, it can go to ${f0(offer)}f.`:`No line yet: ${noLine(D,bi,tr.side,px,pp,farL,tr.px)}.`):P.away<=0?`Price is through your line ${f0(P.ln)}f by ${nf(P.away)}.`:(g=>`Your line is ${g?`the plan's stop, ${f0(P.ln)}f`:`${f0(P.ln)}f`}, ${nf(P.away)} away.`)(openPlan(D,bi,tr.side)&&openPlan(D,bi,tr.side).stop===P.ln)):boxed?`The range ends over ${f0(b.box.hi)}f or under ${f0(b.box.lo)}f.`:b.side?`Wrong ${S>0?'below':'over'} ${f0(b.line)}f, ${nf(Math.abs(px-b.line))} away.`:m<5?'No line yet.':'No line until the first 5-minute range breaks.';
  const ck=tr?T1.ck:[],wi=ck.filter(x=>x.v>0),ag=ck.filter(x=>x.v<0),L3=a=>a.map(x=>x.say).join(', '),net=wi.length-ag.length,held=(tw==='WITH YOU'&&net<=0)||(tw==='AGAINST YOU'&&net>=0);   // the word is held three minutes on purpose (it must not flicker): then the sentence says since when, and what is true now
  const wordS=word==='LINE'?`The ${b.trad.side>0?'up':'down'} move ended at ${f0(b.trad.lv)}f.`:boxed?`${word==='DEAD'?'Quiet':'Sideways'} since ${T(b.since)}.`:back?`${word==='BOUNCING'?'Bouncing':'Falling back'}, ${nf(off)} ${S>0?'under':'over'} the ${T(b.rxm)} ${S>0?'high':'low'}.`:word==='OPENING'?`${ch[0].h}.`:`${cap1(word.toLowerCase())} since ${T(b.since)}.`;
  const g3s=D.gap(bi-2,bi),flowS=g3s>2?'Order flow is not read right now.':Math.abs(b.d3)<.5*b.u3&&!g3s?`${D.fw?'NIFTY buyers':'Buyers'} and sellers are about level.`:cap1(`${D.fw}${b.d3>=0?'buyers':'sellers'} ${LT(b.d3)} in ${g3s?`${3-g3s} of 3`:'3'} min.`);
  const zoneS=zn?`Price is ${Math.abs(zu)>3?'beyond':'in'} your ${zn>0?'sell':'buy'} zone${Math.abs(zu)>3?`, ${Math.abs(zu).toFixed(1)} bands out`:''}.`:'';
  let say={lead:'',t:''};
  if(st.ask==='money'){const l=all.filter(x=>x.t==='W').sort((a,c)=>c.at-a.at||c.sig-a.sig)[0];say={lead:'Where is big money?',t:bmT+(l?` Last in options: ${l.head} at ${T(l.at)}${l.s?`, and ${their(since(l))} since`:', no side'}.`:'')}}
  else if(st.ask==='who'){const n=Math.min(15,bi+1),q15=sum(D.d,bi-14,bi),p15=px-(bi>=15?D.c[bi-15]:D.o[0]),s15=D.spd[bi],lean=s15?s15[2]-s15[0]:0,g15=D.gap(bi-14,bi),nr=g15>=Math.min(n,5),ps=Math.abs(p15)>=.0005*px?Math.sign(p15):0,early=bi<10,qs=!nr&&!early&&Math.abs(q15)>=Math.min(LIM.flow*b.u3,D.fl.lv||Infinity)?Math.sign(q15):0,who=v=>v>0?'Buyers':'Sellers',FW=D.fw;
    const lead=early?ps?`${who(ps)} on price; the lots have no normal yet.`:'Too early: price is level and the lots have no normal yet.':nr?(ps?`${who(ps)} on price; too much order flow is not read.`:'Not clear: price is level and too much order flow is not read.'):ps&&qs?ps===qs?`${who(ps)}.`:`Nobody clearly: ${FW}${who(qs).toLowerCase()} ${qs>0?'bought':'sold'} ${LT(q15)} and price still ${ps>0?'rose':'fell'} ${nf(p15)}.`:ps?`${who(ps)}, on price only: the lots are about level.`:qs?`Nobody yet: ${FW}${who(qs).toLowerCase()} ${qs>0?'bought':'sold'} ${LT(q15)} and price has not moved.`:'Nobody. Price and lots are both about level.';
    say={lead,t:`${n<15?'Since the open':'Last 15 minutes'}: price ${sn(p15)}${nr?`, order flow not read for ${g15} of ${n} minutes`:`, ${FW}${q15>=0?'buyers':'sellers'} ${LT(q15)} net${g15?`, ${g15} minute${g15===1?'':'s'} not read`:''}`}.${s15&&D.seen[bi]?` Option writers push ${Math.abs(lean)<=s15[1]+s15[3]?'neither way':lean>0?'up':'down'}.`:''}${zn?` ${zoneS}`:''}`}}
  else if(st.ask==='wrong')say={lead:'What breaks it?',t:(P.hit?'It is already broken. ':'')+wrongT+(w&&!P.hit?` Next wall ${w.side>0?'up':'down'}: ${nf(w.k)}s ${w.side>0?'calls':'puts'}, ${w.oi}.${w2?` ${w2.side>0?'Up':'Down'}: ${nf(w2.k)}s.`:''}`:'')};
  else if(sel&&sel.t==='S')say={lead:`${T(sel.g.m)}: ${sel.head}.`,t:`${sigSt(sel.g,bi).long} Tabs above: ${T(tm)}.`};
  else if(sel)say={lead:`${T(sel.at)}: ${sel.head}.`,t:`${cap1(sel.size)}. ${sel.s&&bi-sel.at>=3?`${cap1(their(since(sel)))} since.`:cap1(sel.after)+'.'} Tabs above: ${T(tm)}.`};
  else if(chSel)say={lead:`Chapter ${chSel.n}: ${chSel.h}.`,t:`${chSel.l1}. ${chSel.l2}, ${chSel.fo}. Tabs above: ${T(tm)}.`};
  else if(tr)say=tw==='LINE TRADED'?{lead:'Your line has traded.',t:`${f0(P.ln)}f at ${T(P.ts)}. Best was ${sn(T1.bst)} points.`}:tw==='TURNING'?{lead:`Turning since ${T(P.ts)}.`,t:`Best was ${sn(T1.bst)}, now ${sn(P.pts)}.${ag.length?` Against you now: ${L3(ag)}.`:''} ${wrongT}`}:{lead:tw==='WITH YOU'?held?`With you since ${T(P.ts)}.`:'Your side has it.':tw==='AGAINST YOU'?held?`Against you since ${T(P.ts)}.`:'It is against you.':'Nobody has it.',t:`${held?ag.length||wi.length?'Right now, ':'Nothing new either way right now. ':''}${wi.length?`${held?'w':'W'}ith you: ${L3(wi)}. `:''}${ag.length?`${held&&!wi.length?'a':'A'}gainst you: ${L3(ag)}. `:''}${offer!=null?`Your line can ${P.ln==null?'go':'move'} to ${f0(offer)}f.`:wrongT}`};
  else if(lastS)say={lead:`${lastS.side} signal, ${T(lastS.m)}.`,t:`At ${f0(lastS.px)}f, stop ${f0(lastS.stop)}f, ${nf(lastS.stop-lastS.px)} points. ${lastS.ends?`It ends the plan's ${lastS.ends.side}. `:''}${sigSt(lastS,bi).say} ${wordS}${S*lastS.s<0?' The signal is against that move.':''}${lastS.late?' It was filled in later.':''}`};
  else if(lastX)say={lead:`The plan's ${T(lastX.m)} ${lastX.side}: ${sigSt(lastX,bi).end}${sigSt(lastX,bi).pts!=null?`, ${sn(sigSt(lastX,bi).pts)} points`:''}.`,t:`${wordS} ${flowS} ${wrongT}`};
  else if(lastM)say={lead:`${T(lastM.at)}: ${lastM.head}.`,t:`${cap1(lastM.size)}. ${bi-lastM.at>=3?`${cap1(their(since(lastM)))} since.`:'Watching price.'} ${wordS} ${wrongT}`};
  else say={lead:wordS,t:`${flowS}${zn?` ${zoneS}`:''} ${wrongT}`};
  if(tr&&lastS&&!st.ask&&!sel&&!chSel)say.t+=` New ${lastS.side} signal at ${T(lastS.m)}, the plan: ${sigSt(lastS,bi).tag}.`;
  if(st.blind)say={lead:'I can\'t see the market now.',t:st.blind};
  const evs=[];if(!st.blind){if(tr&&!tr.srv&&P.hit)evs.push({id:'h'+(tr.at??tr.m)+(tr.side>0?'L':'S'),t:`Your line has traded, ${f0(P.ln)}f, at ${T(P.ts)}.`});
    if(lastX){const z=sigSt(lastX,bi);evs.push({id:'x'+lastX.id,t:`The plan's ${T(lastX.m)} ${lastX.side}: ${z.end}${z.pts!=null?`, ${sn(z.pts).replace('−','minus ').replace('+','plus ')} points`:''}.`})}
    if(lastS)evs.push({id:'s'+lastS.id,t:`${lastS.side} signal, ${T(lastS.m)}, at ${f0(lastS.px)}f, stop ${f0(lastS.stop)}f. ${lastS.ends?`It ends the plan's ${lastS.ends.side}. `:''}${sigSt(lastS,bi).say}`});
    if(lastM&&lastM.lvl===3)evs.push({id:'m'+lastM.id,t:`${T(lastM.at)}, ${lastM.head}. ${cap1(lastM.size)}.`})}
  const sigl=sgs.slice().reverse().map(x=>({id:x.id,t:T(x.g.m),head:`${x.g.side} ${f0(x.g.px)}f`,up:x.g.s>0,sub:`stop ${f0(x.g.stop)}f, plan: ${x.z.plain}${x.g.why&&!x.z.take?`, ${x.g.why}`:''}${x.g.ends?`. Ended the ${x.g.ends.side}, ${sn(x.g.ends.pts)}`:''}`,d:x.z.take&&(x.on||x.fix!=null)?sn(since(x)):'',dc:dcol(since(x)),end:x.z.short||(x.on?'open':''),bg:sel&&sel.id===x.id?'#fbeee8':'#fff',take:x.z.take,over:!!x.z.end}));
  const g10=a=>{const x=a[bi-10],y=a[bi];return x==null||y==null?null:(y-x)/x*1e4},qt=[[D.pn[0],D.bn,'#b06a0f',D.pc[0]],[D.pn[1],D.sx,'#7c3aed',D.pc[1]]].map(([n,a,c,pv])=>{const v=a[bi],fz=stopped(a,bi);return {n,c,v:v==null?'no price':nf(v),vc:fz!=null?MUT:INK,d:v==null?'':fz!=null?`last ${T(fz)}`:pv?pc((v-pv)/pv*100):'',dc:v==null||fz!=null||!pv?MUT:v>=pv?UPT:DNT}});
  const g3=[D.c,D.bn,D.sx].map(g10),gone=stopped(D.bn,bi)!=null||stopped(D.sx,bi)!=null,up3=g3.every(x=>x!=null&&x>LIM.all),dn3=g3.every(x=>x!=null&&x<-LIM.all),a3=gone||g3.some(x=>x==null)?null:up3?{t:'All 3 rising, 10 min',...TONE[1]}:dn3?{t:'All 3 falling, 10 min',...TONE[-1]}:{t:'All 3 mixed, 10 min',...TONE[0]},lb=bars[bars.length-1];
  return {m,clock,px:nf(px,1)+'f',spot:D.sf[bi]!=null?`about ${nf(spot)}s`:nf(spot,1)+'s',spT:D.sf[bi]!=null?`The index stopped printing at ${T(D.sf[bi])}. Worked out from the future.`:`${D.idx} index`,pxC:D.pdc==null?INK:px>=D.pdc?UPT:DNT,ptC:lb.c>=lb.o?CU:CD,pd:D.pdc==null?'':pc((px-D.pdc)/D.pdc*100),pdT:D.pdc==null?'The last close is not in this frame.':`${sn(px-D.pdc,1)} points from the last close, ${f0(D.pdc)}f`,a3:a3||{t:'',bg:'#fff',bd:'#fff',fg:INK},hasA3:!!a3,tl,i0,selAt:sel?sel.at:null,chE:chSel?chSel.e:null,qt,P,strip,tabT:sel||chSel?`AT ${T(tm)}`:'NOW',past:!!(sel||chSel),tb:sel||chSel?ORB:'transparent',G,vw,zUp:za+zb+(za?'z':''),zDn:zc+zd+(zc?'z':''),za,zc,WP,IX,axis,grid,lad,ceP,peP,gh,mk,mkb:mk.slice().sort((a,c)=>a.z-c.z),labs,small,lines,lead,lnP,lnD,lnW,enP,offP:offer!=null&&inY(offer)?`M0 ${R(Y(offer))}H${PW}`:'',lvP,tri,stP,myP,myZ,holes:holes.map(z=>({x:R(Math.max(0,X(z.a)-ms/2)),w:R(Math.max(2,X(z.b)-X(z.a)+ms)),t:z.b-z.a>=2?`no data ${T(z.a)} to ${T(z.b)}`:''})),fu,fd,mid,cts,tks,lane,sepP,shade,hasShade:!!shade,shx:shade?shade.x:0,shw:shade?shade.w:0,
    py:Math.round(Y(px)-9),pt:nf(px,1),lx:R(xr),lyy:R(Y(px)),
    MW,mp,mdots,mch,mt,mx:R(mX(m)),chapters,money,sigl,sgs,bands:D.bands,lastS:lastS||null,lastX:lastX||null,lastM:lastM||null,planWhy:D.planWhy,smT:`${smaller?`${smaller} smaller mark${smaller>1?'s are':' is'} on the 90 and 45 min charts only.`:''}`,dayT:day?`Net ${D.fw}lots, 3 min a bar,`:`Net ${D.fw}lots a minute,`,ixo:day?.6:.38,say,evs,tr:!!tr,srv:!!(tr&&tr.srv),planLine:st.now&&D.plan?D.plan.line:null,ladT:D.rd[bi]<0?'OI: no chain yet':D.rd[bi]<bi-3?`OI at ${T(D.rd[bi])}, L:`:'OI, L:',ladNo:D.rd[bi]<0,offer,T1,wT:tr&&P.ln==null,cks:ck.map(x=>({k:x.k,t:x.t,i:x.v>0?'✓':x.v<0?'✕':'–',c:x.v>0?UPT:x.v<0?DNT:MUT})),mkt:`Market: ${word==='LINE'?'line traded':word.toLowerCase()} since ${T(b.since)}`,ly,all,show,labsN:labs.length,miss,bars,CX,bw,Y,tm,bi,raw:{px,b,ln,offer,pp}};
}

const api={LT,dayOf,frameOf,boot,model,marksAt,sigSt,tabsAt,firstLine,tradeRun,T,M,nf,sn,f0,pc,cap1,LAST,FLAT,COL:{CU,CD,INK,MUT,ORB,ORT,GR,UPT,DNT},TONE};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.J7R=api;
})(typeof window!=='undefined'?window:this);
