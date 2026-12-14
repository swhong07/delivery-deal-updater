"""웹앱(index.html)을 휴대폰 앱용 www/index.html로 바꿔요.
사용: python app/build_www.py <원본 index.html>
- claude.ai 데이터베이스 대신 GitHub에 올라간 data/deals.json을 받아요.
- 주변 가게는 휴대폰에서 카카오 API로 직접 찾아요(키와 주소는 휴대폰에만 저장)."""
import sys, os, re
src = sys.argv[1]
s = open(src, encoding='utf-8').read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, ('not found', a[:70], s.count(a))
    s = s.replace(a, b)

s = re.sub(r'<meta name="claude:search"[^>]*>\n', '', s)
# 주문하기: 휴대폰에 설치된 배달앱을 바로 열기 (없으면 플레이스토어)
OPEN_APP = r"""const PKG={bm:'com.sampleapp',ce:'com.coupang.mobile.eats',yg:'com.fineapp.yogiyo',dd:'com.shinhan.o2o'};
// 출처 같은 바깥 링크는 휴대폰 브라우저로 열기 (앱 안에서는 새 창이 안 열려요)
document.addEventListener('click',async e=>{
 const a=e.target.closest('a[target="_blank"]');if(!a||a.classList.contains('go'))return;
 const L=window.Capacitor&&window.Capacitor.Plugins&&window.Capacitor.Plugins.AppLauncher;if(!L)return;
 e.preventDefault();
 try{await L.openUrl({url:a.href})}catch(err){location.href=a.href}
});
$('#rank').addEventListener('click',async e=>{
 const a=e.target.closest('a.go');if(!a)return;
 const L=window.Capacitor&&window.Capacitor.Plugins&&window.Capacitor.Plugins.AppLauncher;if(!L)return;
 const app=APPS.find(x=>x.url===a.getAttribute('href')),pkg=app&&PKG[app.id];if(!pkg)return;
 e.preventDefault();
 try{const r=await L.openUrl({url:pkg});if(r&&r.completed)return}catch(err){}
 try{const r=await L.openUrl({url:'market://details?id='+pkg});if(r&&r.completed)return}catch(err){}
 window.open(a.href,'_blank');
});"""
rep('<div class="near" id="near-box" hidden>\n<h2>내 주변 가게</h2>\n<div id="near"></div>\n</div>',
    '<div class="near" id="near-box">\n<h2>내 주변 가게</h2>\n'
    '<div class="addr"><input id="kkey" type="password" placeholder="카카오 REST API 키 (한 번만 입력)" autocomplete="off" style="flex:1;min-width:160px"><button class="ghost sm" id="near-go" type="button">지금 주소 주변 찾기</button></div>\n'
    '<p class="note" id="near-msg">위에서 고른 배달 주소 반경 2km의 프랜차이즈 매장을 찾아요. 키와 결과는 이 휴대폰에만 저장돼요.</p>\n'
    '<div id="near"></div>\n</div>')
rep("// shared: 실시간 DB(없으면 기본 데이터)", "// shared: GitHub의 할인 데이터(없으면 기본 데이터)")
rep("L.textContent=live==='on'?'실시간 연결됨'+(liveAt?' · 마지막 변경 '+liveAt:'')+(checked?' · 확인 '+checked:''):live==='off'?'실시간 연결 안 됨 · 기본 데이터로 계산 중':'연결 중…'",
    "L.textContent=live==='on'?'할인 조사 '+(liveAt?liveAt.slice(5,10).replace('-','/')+' '+liveAt.slice(11,16):'')+(checked?' · '+checked+'에 받아옴':'')+' · 조사는 매일 오후 5시':live==='off'?'데이터를 못 받았어요'+(checked?' · '+checked:'')+' · 저장된 데이터로 계산 중':'불러오는 중…'")
rep("live==='off'?'로그인한 상태에서 열면 새 할인 소식이 여기에 바로 표시돼요.'", "live==='off'?'인터넷 연결을 확인하고 새로고침을 눌러 주세요.'")
rep("let near=[];", "let near=load('ppr.near',[]);")
rep("if(!near.length){box.hidden=true;return}\n box.hidden=false;", "if(!near.length){$('#near').innerHTML='';return}")
a = s.index('let DB=null,checked=')
b = s.index('function fillAddr(){')
s = s[:a] + r"""const DATA=['https://raw.githubusercontent.com/swhong07/delivery-deal-updater/refs/heads/main/data/deals.json','https://raw.githubusercontent.com/swhong07/delivery-deal-updater/refs/heads/claude/deal-data/data/deals.json'];
const DATA2='https://cdn.jsdelivr.net/gh/swhong07/delivery-deal-updater@main/data/deals.json';
let checked='',lastErr='';
const tmo=(p,ms)=>Promise.race([p,new Promise((_,j)=>setTimeout(()=>j(new Error('응답 없음')),ms))]);
async function getJson(u){const r=await tmo(fetch(u+(u.includes('?')?'&':'?')+'t='+Date.now()),8000);if(!r.ok)throw new Error('HTTP '+r.status);return tmo(r.json(),5000)}
const hm=()=>{const d=new Date();return String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0')};
function apply(d){
 if(Array.isArray(d.promos)&&d.promos.length)shared=d.promos.map(p=>({...p}));
 feed=(Array.isArray(d.updates)?d.updates:[]).slice().sort((x,y)=>String(y.at||'').localeCompare(String(x.at||''))).slice(0,20);
 liveAt=String(d.updatedAt||'');
}
async function pull(){
 const got=[],errs=[];
 await Promise.all(DATA.map(async u=>{try{got.push(await getJson(u))}catch(e){errs.push(e.message)}}));
 if(!got.length){try{got.push(await getJson(DATA2))}catch(e){errs.push(e.message)}}
 if(!got.length)throw new Error(errs[0]||'받지 못함');
 got.sort((x,y)=>String(y.updatedAt||'').localeCompare(String(x.updatedAt||'')));
 return got[0];
}
async function refresh(){
 const b=$('#refresh');b.disabled=true;b.textContent='불러오는 중…';
 try{const d=await pull();save('ppr.data',d);apply(d);live='on';checked=hm();sync();render()}
 catch(e){if(live!=='on')live='off';checked='실패('+e.message+')'}
 finally{b.disabled=false;b.textContent='새로고침';renderFeed()}
}
function connect(){const c=load('ppr.data',null);if(c){apply(c);sync();render()}refresh()}

const KB={'BHC':['bhc치킨',['bhc']],'BBQ':['BBQ치킨',['bbq']],'교촌치킨':['교촌치킨',['교촌']],'굽네치킨':['굽네치킨',['굽네']],'처갓집양념치킨':['처갓집양념치킨',['처갓집']],'도미노피자':['도미노피자',['도미노']],'피자헛':['피자헛',['피자헛']],'버거킹':['버거킹',['버거킹']],'푸라닭':['푸라닭치킨',['푸라닭']],'노랑통닭':['노랑통닭',['노랑통닭']],'네네치킨':['네네치킨',['네네']],'멕시카나':['멕시카나치킨',['멕시카나']],'자담치킨':['자담치킨',['자담']],'호식이두마리치킨':['호식이두마리치킨',['호식이']],'파파존스':['파파존스',['파파존스']],'미스터피자':['미스터피자',['미스터피자']],'피자알볼로':['피자알볼로',['알볼로']],'맥도날드':['맥도날드',['맥도날드']],'롯데리아':['롯데리아',['롯데리아']],'맘스터치':['맘스터치',['맘스터치']],'KFC':['KFC',['kfc']],'원할머니보쌈족발':['원할머니보쌈족발',['원할머니']],'가장맛있는족발':['가장맛있는족발',['가장맛있는족발']],'족발야시장':['족발야시장',['족발야시장']],'동대문엽기떡볶이':['동대문엽기떡볶이',['엽기떡볶이']],'신전떡볶이':['신전떡볶이',['신전']],'배떡':['배떡',['배떡']],'청년다방':['청년다방',['청년다방']]};
const SKIPN=/스카이돔|\d루|외야|\d층|주차장/;
async function kget(key,path,q){
 const r=await tmo(fetch('https://dapi.kakao.com'+path+'?'+new URLSearchParams(q),{headers:{Authorization:'KakaoAK '+key}}),10000);
 if(!r.ok)throw new Error(r.status===401?'키가 맞지 않아요':r.status===403?'카카오맵 사용 설정이 꺼져 있어요':'카카오 오류 '+r.status);
 return r.json();
}
async function findNear(){
 const key=$('#kkey').value.trim(),x=A(),m=$('#near-msg'),b=$('#near-go');
 save('ppr.kakao',key);
 if(!key){m.textContent='카카오 REST API 키를 먼저 넣어 주세요.';return}
 if(!x.addr){m.textContent='오른쪽 배달 주소에서 도로명 주소가 있는 주소를 골라 주세요.';return}
 b.disabled=true;m.textContent='찾는 중… (30초쯤 걸려요)';
 try{
  let g=(await kget(key,'/v2/local/search/address.json',{query:x.addr})).documents;
  if(!g.length)g=(await kget(key,'/v2/local/search/keyword.json',{query:x.addr})).documents;
  if(!g.length)throw new Error('주소를 찾지 못했어요');
  const {x:lx,y:ly}=g[0],stores=[];
  for(const [brand,[q,must]] of Object.entries(KB)){
   const d=(await kget(key,'/v2/local/search/keyword.json',{query:q,x:lx,y:ly,radius:2000,sort:'distance',size:15})).documents;
   for(const p of d){const n=p.place_name;if(!must.some(w=>n.toLowerCase().includes(w))||SKIPN.test(n))continue;
    stores.push({brand,name:n,dist:+p.distance||0,road:p.road_address_name||p.address_name||'',url:p.place_url||''})}
  }
  stores.sort((a,b)=>a.dist-b.dist);
  const d=new Date(),at=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')+' '+hm();
  near=[{label:x.name,radius:2000,at,stores}];save('ppr.near',near);renderNear();
  m.textContent=x.name+' 주변에서 '+stores.length+'곳을 찾았어요.';
 }catch(e){m.textContent='찾지 못했어요: '+e.message}
 b.disabled=false;
}

""" + s[b:]
rep("$('#refresh').addEventListener('click',refresh);",
    "$('#refresh').addEventListener('click',refresh);\n$('#kkey').value=load('ppr.kakao','');\n$('#near-go').addEventListener('click',findNear);\n" + OPEN_APP)
assert 'window.claude' not in s
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'www', 'index.html')
open(out, 'w', encoding='utf-8').write(s)
print('ok', out, len(s))
