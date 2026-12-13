"""주소 주변 프랜차이즈 매장 찾기 (카카오 로컬 API).
사용: python near.py "집=<도로명 주소>" ["회사=<도로명 주소>"]  (주소를 안 주면 환경 변수 HOME_ADDRESS 사용)
결과: near.json (앱 DB의 near 컬렉션에 넣을 문서들)"""
import re, json, sys, os, urllib.request, urllib.parse, datetime, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
# 카카오 REST 키: 환경 변수 KAKAO_REST_KEY (클라우드 환경의 비밀 값). 없으면 같은 폴더의 kakao_key.txt
KEY = os.environ.get('KAKAO_REST_KEY') or open(os.path.join(HERE, 'kakao_key.txt'), encoding='utf-8').read().strip()
RADIUS = 2000
# 배달 안 하는 매장(야구장 매점 등) 제외
SKIP = re.compile(r'스카이돔|\d루|외야|\d층|주차장')
# 앱의 브랜드 이름 -> 카카오 검색어, 장소 이름에 들어가야 할 말
BRANDS = {
 'BHC': ('bhc치킨', ['bhc']), 'BBQ': ('BBQ치킨', ['bbq']), '교촌치킨': ('교촌치킨', ['교촌']),
 '굽네치킨': ('굽네치킨', ['굽네']), '처갓집양념치킨': ('처갓집양념치킨', ['처갓집']),
 '도미노피자': ('도미노피자', ['도미노']), '피자헛': ('피자헛', ['피자헛']), '버거킹': ('버거킹', ['버거킹']),
 '푸라닭': ('푸라닭치킨', ['푸라닭']), '노랑통닭': ('노랑통닭', ['노랑통닭']), '네네치킨': ('네네치킨', ['네네']),
 '멕시카나': ('멕시카나치킨', ['멕시카나']), '자담치킨': ('자담치킨', ['자담']), '호식이두마리치킨': ('호식이두마리치킨', ['호식이']),
 '파파존스': ('파파존스', ['파파존스']), '미스터피자': ('미스터피자', ['미스터피자']), '피자알볼로': ('피자알볼로', ['알볼로']),
 '맥도날드': ('맥도날드', ['맥도날드']), '롯데리아': ('롯데리아', ['롯데리아']), '맘스터치': ('맘스터치', ['맘스터치']), 'KFC': ('KFC', ['kfc']),
 '원할머니보쌈족발': ('원할머니보쌈족발', ['원할머니']), '가장맛있는족발': ('가장맛있는족발', ['가장맛있는족발']), '족발야시장': ('족발야시장', ['족발야시장']),
 '동대문엽기떡볶이': ('동대문엽기떡볶이', ['엽기떡볶이']), '신전떡볶이': ('신전떡볶이', ['신전']), '배떡': ('배떡', ['배떡']), '청년다방': ('청년다방', ['청년다방']),
}
def get(path, **q):
    url = 'https://dapi.kakao.com' + path + '?' + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={'Authorization': 'KakaoAK ' + KEY})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f'카카오 API 오류 {e.code}: {e.read().decode()[:200]}')
args = sys.argv[1:] or (['집=' + os.environ['HOME_ADDRESS']] if os.environ.get('HOME_ADDRESS') else [])
if not args:
    sys.exit('주소를 인자나 HOME_ADDRESS 환경 변수로 주세요.')
out = []
now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
for arg in args:
    label, addr = arg.split('=', 1)
    g = get('/v2/local/search/address.json', query=addr)['documents']
    if not g:
        g = get('/v2/local/search/keyword.json', query=addr)['documents']
    if not g:
        print('주소를 찾지 못함:', addr); continue
    x, y = g[0]['x'], g[0]['y']
    stores = []
    for brand, (q, must) in BRANDS.items():
        docs = get('/v2/local/search/keyword.json', query=q, x=x, y=y, radius=RADIUS, sort='distance', size=15)['documents']
        for d in docs:
            name = d['place_name']
            if not any(m in name.lower() for m in must) or SKIP.search(name):
                continue
            stores.append({'brand': brand, 'name': name, 'dist': int(d['distance'] or 0),
                           'road': d.get('road_address_name') or d.get('address_name', ''),
                           'phone': d.get('phone', ''), 'url': d.get('place_url', '')})
    stores.sort(key=lambda s: s['dist'])
    out.append({'id': 'near-' + hashlib.md5(label.encode()).hexdigest()[:8], 'label': label, 'addr': addr,
                'radius': RADIUS, 'at': now, 'stores': stores})
    print(f'{label}: 매장 {len(stores)}곳')
json.dump(out, open(os.path.join(HERE, 'near.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
