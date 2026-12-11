"""Ajoute un relevé (JSON) aux deux Excel et régénère les CSV du dashboard.
Usage : python3 maj.py releves/AAAA-MM-JJ.json
JSON : {"date_heure_releve":"2026-12-11 10:00","methode":"...","releve_par":"...",
 "nouvelles_representations":[{"id_representation","id_spectacle","salle","titre","artiste","genre_principal","date","heure","configuration","source"}],
 "observations":[{"id_representation","statut_origine","statut_commun","source","remarque",
   "categories":[{"categorie","prix_eur","epuisee":"oui|non"}]}]}
statut_commun : Disponible | Limité | Complet | Inconnu. categories vide = épuisées non visibles.
prix_eur peut être null (prix non affiché). Option Accor : "estimation_plan_pct" et "marge_plan_pts" (lecture visuelle du plan).
Dôme et Accor : programmation et prix (statut « Programmation ») ; à J-1, l'équipe dépose les captures (types de billet + plan) et on ajoute un relevé avec remplissage (décision du 10/12, 13h08)."""
import sys, json, re, numpy as np, pandas as pd
from openpyxl import load_workbook
D=__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))+"/"
ST,DY=D+'donnees_statiques.xlsx',D+'releves_dynamiques.xlsx'
MARGE={'Philharmonie de Paris':10,'Théâtre des Champs-Élysées':5,'Dôme de Paris':10,'Accor Arena':15}
PARTS_PHI={6:[30,22,18,13,10,7],3:[40,35,25],1:[100]}
LAB={'Théâtre des Champs-Élysées':{'♥ ORCH.':6,'Cat. 1':30,'Cat. 2':24,'Cat. 3':12,'Cat. 4':14,'Cat. 5':7,'Cat. 6':5,'Cat. 7':2},
 'Accor Arena':{'Categorie Or':15,'Categorie 1':30,'Categorie 2':20,'Early Entrance':5,'Fosse':30,'Places assises':65},
 'Dôme de Paris':{'Carre Or':15,'Prestige':15,'Categorie Diamant':10,'Categorie Or':15,'Premium':10,'Premiers Rangs':5,'Categorie 1':30,'Categorie 2':25,'Categorie 3':20,'Categorie 4':10,'Categorie 5':8,'Visibilite Reduite':3,'Fosse':35,'Piste De Danse':35}}
COURT={'Philharmonie de Paris':'Philharmonie','Dôme de Paris':'Dôme','Théâtre des Champs-Élysées':'TCE','Accor Arena':'Accor Arena'}
JAUGE={'Philharmonie de Paris':2400,'Théâtre des Champs-Élysées':1965,'Dôme de Paris':4400,'Accor Arena':None}

def sheet(path,name,hdr):
    return pd.read_excel(path,sheet_name=name,header=hdr)
def fl(v): return None if v is None or v=='' else float(v)
def write(path,name,df,hdr):
    wb=load_workbook(path); ws=wb[name]; r0=hdr+1
    cols=[c.value for c in ws[r0]]
    for extra in [c for c in df.columns if c not in cols and name=='Relevés']:
        ws.cell(r0,len(cols)+1,extra); cols.append(extra)
    if ws.max_row>r0: ws.delete_rows(r0+1,ws.max_row-r0)
    for i,row in enumerate(df[cols].itertuples(index=False),r0+1):
        for j,v in enumerate(row,1):
            if v is None or (isinstance(v,float) and np.isnan(v)) or v is pd.NA: continue
            ws.cell(i,j,v.item() if hasattr(v,'item') else v)
    ws.auto_filter.ref=f"A{r0}:{ws.cell(r0,len(cols)).column_letter}{r0+len(df)}"
    wb.save(path)
def parts(salle,cats):
    n=len(cats)
    if salle=='Philharmonie de Paris':
        w=PARTS_PHI.get(n,[100/n]*n)
        key=lambda c:0 if 'unique' in c else int(re.sub(r'\D','',c) or 0)
        o={c:i for i,c in enumerate(sorted(cats,key=key))}; p=[w[o[c]] for c in cats]
    else: p=[LAB.get(salle,{}).get(c,100/n) for c in cats]
    s=sum(p); return [round(x/s*100,1) for x in p]

def main(fp):
    J=json.load(open(fp))
    REP=sheet(ST,'Représentations',0); SPE=sheet(ST,'Spectacles',0)
    REL=sheet(DY,'Relevés',0); PRI=sheet(DY,'Prix par catégorie',0)
    for r in J.get('nouvelles_representations',[]):
        if r['id_representation'] in set(REP.id_representation): continue
        if r['id_spectacle'] not in set(SPE.id_spectacle):
            SPE=pd.concat([SPE,pd.DataFrame([dict(id_spectacle=r['id_spectacle'],salle=r['salle'],titre=r['titre'],artiste=r.get('artiste',''),genre_principal=r['genre_principal'],confiance='3 · Choix IA (à relire)',choisi_par='IA',nb_representations=1)])])
        REP=pd.concat([REP,pd.DataFrame([dict(id_representation=r['id_representation'],id_spectacle=r['id_spectacle'],salle=r['salle'],titre=r['titre'],genre_principal=r['genre_principal'],date=r['date'],heure=r.get('heure',''),configuration=r.get('configuration',''),jauge_salle_estimee=JAUGE.get(r['salle']),source=r.get('source',''))])])
    rep=REP.set_index('id_representation')
    t=J['date_heure_releve']; new_rel,new_pri=[],[]
    for o in J['observations']:
        rid=o['id_representation']; r=rep.loc[rid]; salle=r.salle
        n=int(REL[REL.id_representation==rid].num_releve.max()) + 1 if (REL.id_representation==rid).any() else 1
        cats=o.get('categories',[]); p=parts(salle,[c['categorie'] for c in cats]) if cats else []
        for c,pp in zip(cats,p): new_pri.append(dict(id_representation=rid,num_releve=n,salle=salle,categorie=c['categorie'],prix_eur=fl(c.get('prix_eur')),epuisee=c['epuisee'],part_jauge_estimee_pct=pp,prix_des_tarif_reduit='non',source=o.get('source','')))
        sc=o['statut_commun']; ep=sum(1 for c in cats if c['epuisee']=='oui') if cats else None
        if sc=='Complet' and cats: ep=len(cats)
        fill=100.0 if sc=='Complet' else (round(sum(pp for c,pp in zip(cats,p) if c['epuisee']=='oui')) if cats else None)
        mg=0 if sc=='Complet' else MARGE[salle]
        prix=[fl(c['prix_eur']) for c in cats if c.get('prix_eur') is not None]; dispo=[fl(c['prix_eur']) for c in cats if c['epuisee']=='non' and c.get('prix_eur') is not None]
        txt='Complet' if sc=='Complet' else (f"au moins {int(fill)} % (± {mg} pts) · {ep} catégories sur {len(cats)} épuisées" if cats else 'Non mesurable (catégories non visibles)')
        new_rel.append(dict(id_representation=rid,num_releve=n,salle=salle,titre=r.titre,genre_principal=r.genre_principal,date=str(r.date)[:10],heure=r.heure,date_heure_releve=t,
          jours_avant_spectacle=(pd.Timestamp(str(r.date)[:10])-pd.Timestamp(t[:10])).days,statut_origine=o.get('statut_origine',''),statut_commun=sc,
          nb_categories=len(cats) or None,nb_categories_epuisees=ep,categories_epuisees_texte=f'{ep} sur {len(cats)}' if cats else '',remplissage_min_pct=fill,marge_pts=mg,remplissage_texte=txt,
          prix_min=min(prix) if prix else None,prix_max=max(prix) if prix else None,prix_min_encore_en_vente=min(dispo) if dispo and sc!='Complet' else None,
          methode=J.get('methode',''),releve_par=J.get('releve_par',''),remarque=o.get('remarque',''),
          estimation_plan_pct=o.get('estimation_plan_pct'),marge_plan_pts=o.get('marge_plan_pts')))
    REL=pd.concat([REL,pd.DataFrame(new_rel)],ignore_index=True); PRI=pd.concat([PRI,pd.DataFrame(new_pri)],ignore_index=True)
    f=PRI[PRI.epuisee=='oui'].groupby(['id_representation','num_releve']).part_jauge_estimee_pct.sum()
    REL['remplissage_min_pct']=[100.0 if s=='Complet' else (round(f.get((i,n),0.0)) if pd.notna(e) else None) for i,n,s,e in zip(REL.id_representation,REL.num_releve,REL.statut_commun,REL.nb_categories_epuisees)]
    write(ST,'Représentations',REP,0); write(ST,'Spectacles',SPE,0); write(DY,'Relevés',REL,0); write(DY,'Prix par catégorie',PRI,0)
    export(REP,REL,PRI); print(f'{len(new_rel)} relevés ajoutés, {len(new_pri)} lignes de prix')

def export(REP,REL,PRI):
    REP=REP.copy(); REP['date']=REP.date.astype(str).str[:10]; REL=REL.copy()
    f=PRI[PRI.epuisee=='oui'].groupby(['id_representation','num_releve']).part_jauge_estimee_pct.sum()
    REL['remplissage_min_pct']=[100.0 if s=='Complet' else (round(f.get((i,n),0.0)) if pd.notna(e) else None) for i,n,s,e in zip(REL.id_representation,REL.num_releve,REL.statut_commun,REL.nb_categories_epuisees)]
    V=REP[['id_representation','salle','titre','genre_principal','date','heure','jauge_salle_estimee']].merge(
      REL.reindex(columns=['id_representation','num_releve','date_heure_releve','jours_avant_spectacle','statut_commun','nb_categories','nb_categories_epuisees','remplissage_min_pct','marge_pts','prix_min','prix_max','prix_min_encore_en_vente','methode','estimation_plan_pct','marge_plan_pts','remarque']),on='id_representation',how='left')
    G=sheet(ST,'Grille de prix',0); G=G[G.salle=='Dôme de Paris']
    gd=G.groupby('id_representation').agg(n=('categorie','size'),mn=('prix_eur','min'),mx=('prix_eur','max'))
    dm=V.salle.isin(['Dôme de Paris','Accor Arena'])&V.num_releve.isna()
    V.loc[dm,'statut_commun']='Programmation'; V.loc[dm,'nb_categories']=V.loc[dm,'id_representation'].map(gd.n)
    V.loc[dm,'prix_min']=V.loc[dm,'id_representation'].map(gd.mn); V.loc[dm,'prix_max']=V.loc[dm,'id_representation'].map(gd.mx)
    V.loc[dm,'methode']='Programmation et prix publiés · capture de la billetterie à fournir à J-1'
    V['salle']=V.salle.map(COURT)
    V=V.rename(columns={'genre_principal':'genre','date_heure_releve':'date_releve','jours_avant_spectacle':'jours_avant','statut_commun':'statut','nb_categories':'cat_total','nb_categories_epuisees':'cat_epuisees','remplissage_min_pct':'remplissage_min','marge_pts':'marge','estimation_plan_pct':'estimation_plan','marge_plan_pts':'marge_plan','prix_min_encore_en_vente':'prix_min_en_vente','jauge_salle_estimee':'jauge'})
    V['num_releve']=V.num_releve.fillna(0).astype(int); V['statut']=V.statut.fillna('Non relevé')
    V['cle']=V.id_representation+'|'+V.num_releve.astype(str)
    V['dernier']=np.where(V.num_releve==V.groupby('id_representation').num_releve.transform('max'),'oui','non')
    V['methode']=V.methode.fillna(V.salle.map({'Dôme':'À relever : capture billetterie J-1','Accor Arena':'À relever : capture billetterie J-1','Philharmonie':'À relever : liste publique','TCE':'À relever : billetterie publique'}))
    # Fourchette et estimation (décision Jessica, 10/12 14h14) : borne basse = catégories épuisées ;
    # borne haute = 100 % tant qu'une catégorie est en vente ; estimation = borne basse + K x (100 - borne basse),
    # K = 0,5 si « dernières places » (Limité), 0,25 si Disponible ; la lecture du plan (Accor/Dôme) remplace K si fournie.
    mn=pd.to_numeric(V.remplissage_min,errors='coerce'); ep=pd.to_numeric(V.estimation_plan,errors='coerce')
    K=V.statut.map({'Limité':0.5,'Disponible':0.25,'Inconnu':0.25})
    est=np.where(V.statut.eq('Complet'),100,mn+K*(100-mn)); est=np.where(ep.notna()&mn.notna(),np.maximum(ep,mn),est)
    V['remplissage_max']=np.where(mn.notna()|V.statut.eq('Complet'),100,np.nan); V['remplissage_estime']=np.round(est/5)*5
    V.loc[mn.isna()&~V.statut.eq('Complet'),'remplissage_estime']=np.nan
    for c in ['cat_total','cat_epuisees','remplissage_min','marge','jours_avant','jauge','estimation_plan','marge_plan','remplissage_max','remplissage_estime']: V[c]=pd.to_numeric(V[c],errors='coerce').round().astype('Int64')
    V['heure']=V.heure.fillna('').astype(str).str[:5]
    V.sort_values(['date','heure','salle','num_releve']).to_csv(D+'export/veille.csv',index=False)
    P=pd.concat([PRI,G[~G.id_representation.isin(set(PRI.id_representation))].assign(num_releve=0,epuisee='')],ignore_index=True); P['cle']=P.id_representation+'|'+P.num_releve.astype(int).astype(str); P['cle_cat']=P.cle+'|'+P.categorie
    P.sort_values(['cle','prix_eur'],ascending=[True,False])[['cle','cle_cat','categorie','prix_eur','epuisee','part_jauge_estimee_pct']].rename(columns={'prix_eur':'prix','part_jauge_estimee_pct':'part_jauge'}).to_csv(D+'export/prix.csv',index=False)

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--export':
        export(sheet(ST,'Représentations',0),sheet(DY,'Relevés',0),sheet(DY,'Prix par catégorie',0))
    else: main(sys.argv[1])
