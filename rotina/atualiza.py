"""Aplica uma leitura do painel no site: dados.json, index.html (data, elenco e caixa cifrado) e sw.js (versão).
Uso: python3 rotina/atualiza.py lista            (multas de hoje na base, da maior para a menor, para comparar)
     python3 rotina/atualiza.py leitura.json [--grava]
leitura.json: {"lido":"2026-12-29T14:30-03:00","caixa":282,"folha":42,"elenco":{"Nome completo":passe_k,...},
 "multas":{"Nome":passe_k ou "Nome @Clube":passe_k}, "completa_ate":7,   # leu todos os passes acima disso
 "venda":{"Nome":preco_k ou 0 sem preço}, "transf":[["AAAA-MM-DD","Nome","Clube origem","Clube destino","VENDA|PARCELADA|EMPRESTIMO|LEILAO|MULTA",valor_k]], "renomeia":{"Clube antigo":"Clube novo"}}
Nome precisa bater com exatamente um jogador; se houver dois, use 'Nome @Clube'. Nada é gravado se houver erro."""
import json,sys,re,unicodedata,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path.insert(0,R)
f=lambda s:unicodedata.normalize('NFD',s.replace('ı','i').replace('ø','o').replace('Ø','O').replace('đ','d').replace('Đ','D').replace('ł','l')).encode('ascii','ignore').decode().lower().strip()
A=json.load(open(R+'/dados.json'))
if sys.argv[1]=='lista':
    G={}
    for p in A:
        if p['t'] not in ('Sem contrato','Jogadores Genericos') and not p.get('lv') and p['ps']>7:G.setdefault(p['ps'],[]).append(p['n']+(' [leilão]' if p['t']=='Leilão' else '')+(f" [à venda {p['v']}]" if 'v' in p else ''))
    for k in sorted(G,reverse=True):print(f'{k:g}:',', '.join(G[k]))
    print('\nÀ venda na base:','; '.join(f"{p['n']} {p['v']}" for p in A if 'v' in p));h=sorted([[x[0],p['n'],x[1],x[3]] for p in A for x in p.get('h',[])],reverse=True)[:15];print('\nÚltimas vendas na base:',h);print('\nParma na base:',[(p['n'],p['ps']) for p in A if p['t']=='Parma']);print(re.search(r"const LIDO='[^']*'",open(R+'/index.html').read())[0]);sys.exit()
L=json.load(open(sys.argv[1]));er=[];mu=[]
FORA={'Leilão','Sem contrato','Jogadores Genericos'}
def acha(n):
    c=None
    if ' @' in n:n,c=n.split(' @')
    k=f(n);C=[p for p in A if not c or f(p['t'])==f(c)]
    for t in (lambda p:f(p['n'])==k,lambda p:f(p['n']).endswith(' '+k) or f(p['n']).startswith(k+' '),lambda p:all(w in f(p['n']).split() for w in k.split())):
        q=[p for p in C if t(p)]
        if len(q)>1 and not c:
            z=[p for p in q if p['t'] not in FORA and not p.get('lv')];q=z if len(z)==1 else q
        if len(q)==1:return q[0]
        if q:er.append(f'{n}: {len(q)} jogadores: '+', '.join(f"{p['n']} @{p['t']}" for p in q[:5]));return None
    er.append(f'{n}: não achei');return None
for a,b in L.get('renomeia',{}).items():
    for p in A:
        if p['t']==a:p['t']=b
TP={'VENDA':0,'LEILAO':1,'MULTA':2,'PARCELADA':3}
for d,n,de,pa,t,v in sorted(L.get('transf',[]),key=lambda x:x[0]):
    p=acha(n)
    if not p:continue
    if p['t'] not in (de,pa):er.append(f'{n}: está no {p["t"]}, não no {de}')
    p['t']=pa
    if pa not in FORA:p.pop('lv',None)
    if t!='EMPRESTIMO' and v:
        h=[d[:10],v,TP[t],pa]
        if h not in p.get('h',[]):p['h']=([h]+p.get('h',[]))[:5];mu.append(f'venda {p["n"]} {v}k {de} -> {pa}')
vi=set()
for n,v in L.get('multas',{}).items():
    p=acha(n)
    if not p:continue
    if p['i'] in vi:er.append(f'{n}: repetido ({p["n"]})')
    vi.add(p['i']);v=round(v,1)
    if p['ps']!=v:mu.append(f'multa {p["n"]} ({p["t"]}) {p["ps"]} -> {v}');p['ps']=v
if L.get('completa_ate') is not None and L.get('inteira'):
    for p in A:
        if p['i'] not in vi and p['t'] not in FORA and not p.get('lv') and p['ps']>L['completa_ate']:er.append(f'{p["n"]} ({p["t"]}) tinha {p["ps"]} e não apareceu')
if 'venda' in L:
    V={}
    for n,v in L['venda'].items():
        p=acha(n)
        if p:V[p['i']]=v
    for p in A:
        o=p.pop('v',None);w=V.get(p['i'])
        if w is not None:p['v']=w
        if o!=w:mu.append(f'anúncio {p["n"]}: {o} -> {w}')
E={}
for n,v in L.get('elenco',{}).items():
    p=acha(n)
    if p:
        E[p['i']]=v;p['t']='Parma';p.pop('lv',None)
        if p['ps']!=v:mu.append(f'elenco {p["n"]} {p["ps"]} -> {v}');p['ps']=v
if E:
    for p in A:
        if p['t']=='Parma' and p['i'] not in E:er.append(f'{p["n"]} está no Parma na base e não no painel: falta a transferência')
    s=sum(E.values())/10
    if abs(s-L['folha'])>.06:er.append(f'folha não fecha: soma {s}, painel {L["folha"]}')
print(len(mu),'mudanças');print('\n'.join(mu));print('\nERROS',len(er));print('\n'.join(er))
if er and '--grava' in sys.argv:sys.exit('NADA GRAVADO: resolva os erros')
if '--grava' in sys.argv:
    open(R+'/dados.json','w').write('['+',\n'.join(json.dumps(p,ensure_ascii=False,separators=(',',':')) for p in A)+']')
    s=open(R+'/index.html').read()
    import base64,hashlib,time
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
    m=re.search(r"CXP=\{x:'([^']+)',y:'([^']+)'\}",s);n=lambda t:int.from_bytes(base64.urlsafe_b64decode(t+'='*(-len(t)%4)),'big')
    e=ec.generate_private_key(ec.SECP256R1());z=hashlib.sha256(e.exchange(ec.ECDH(),ec.EllipticCurvePublicNumbers(n(m[1]),n(m[2]),ec.SECP256R1()).public_key())).digest();iv=os.urandom(12)
    c=AESGCM(z).encrypt(iv,json.dumps({'d':L['lido'],'c':L['caixa']}).encode(),None);cx='.'.join(base64.b64encode(t).decode() for t in (e.public_key().public_bytes(Encoding.X962,PublicFormat.UncompressedPoint),iv,c))
    s,k=re.subn(r"const LIDO='[^']*',P25=\{[^}]*\},CX='[^']*';","const LIDO='%s',P25={%s},CX='%s';"%(L['lido'],','.join(f'{i}:{v:g}' for i,v in E.items()),cx),s,count=1);assert k==1
    D=time.strftime('%Y%m%d%H%M');s,k=re.subn(r'dados\.json\?v=\d+','dados.json?v='+D,s);assert k>=1
    open(R+'/index.html','w').write(s);w=open(R+'/sw.js').read();w,k=re.subn(r'(\d+\.\d+\.\d+)-\d{12}',r'\1-'+D,w);assert k>=1;open(R+'/sw.js','w').write(w);print('GRAVADO')
