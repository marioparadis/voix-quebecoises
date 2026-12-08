# Fabrique la version publique (sans serveur, sans clé) de la page « Choisir nos voix québécoises ».
# Usage : python -I fabrique.py <dossier mon-test> <dossier de sortie>
import json, pathlib, shutil, sys, datetime

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)

voix = json.loads((src / 'voix-bibliotheque.json').read_text(encoding='utf-8'))
fch = src / 'voix-choisies.json'
choix = json.loads(fch.read_text(encoding='utf-8')) if fch.exists() else {'gardees': [], 'zoe': ''}
choix = {'gardees': choix.get('gardees', []), 'zoe': choix.get('zoe', '')}
jour = datetime.date.today().isoformat()

# Données lisibles par les autres agents
(dst / 'voix.json').write_text(json.dumps({'maj': jour, 'source': 'Bibliothèque de voix ElevenLabs, accent québécois', 'voix': voix}, ensure_ascii=False, indent=1), encoding='utf-8')
(dst / 'choix-mario.json').write_text(json.dumps({'maj': jour, **choix}, ensure_ascii=False, indent=1), encoding='utf-8')

# Copie locale des extraits (gardée sur le PC seulement, jamais publiée)
ext = dst / 'extraits'
ext.mkdir(exist_ok=True)
for f in (src / 'voix-extraits').glob('*.mp3'):
    if not (ext / f.name).exists():
        shutil.copy2(f, ext / f.name)
(dst / '.gitignore').write_text('extraits/\n', encoding='utf-8')

page = (src / 'voix-choix.html').read_text(encoding='utf-8')

def remplace(vieux, neuf):
    global page
    assert page.count(vieux) == 1, vieux[:60]
    page = page.replace(vieux, neuf)

remplace('<title>Choisir nos voix québécoises · Mon test privé</title>', '<title>Les voix québécoises de Mario Paradis</title>')
remplace('<h1>Choisir nos voix québécoises</h1>', '<h1>Les voix québécoises de Mario Paradis</h1>')
remplace('<p style="margin:8px 0 0">Version privée de test. Écoute, puis touche « Je la garde ». Ensuite, dis-moi juste « prends la voix de Mathieu », et je saurai laquelle. <a href="/#famille">Retour à mon avatar</a></p>',
         '<p style="margin:8px 0 0">Toutes les voix à l\'accent québécois de la bibliothèque ElevenLabs, avec un extrait à écouter. Les voix choisies par Mario sont en haut. Pour les agents : la liste complète est dans <a href="voix.json">voix.json</a> et les choix de Mario dans <a href="choix-mario.json">choix-mario.json</a>.</p>')
remplace('<h2 id="tGarde">Mes voix gardées</h2>', '<h2 id="tGarde">Les voix gardées</h2>')
remplace('<p style="margin:0 0 10px">Touche ce bouton. Une voix doit dire une petite phrase.</p>', '<p style="margin:0 0 10px">Touche ce bouton. Une voix doit dire une petite phrase.</p>')

donnees = json.dumps({'voix': voix, 'choix': choix}, ensure_ascii=False).replace('</', '<\\/')
remplace('<script>\nconst $ = id', '<script>\nconst DONNEES = ' + donnees + ';\nconst CLE = \'voix-qc-choix\';\nconst $ = id')
remplace("""    [voix, choix] = await Promise.all([fetch('/voix/bibliotheque').then(r => r.json()), fetch('/voix/choix').then(r => r.json())]);
    choix = {gardees: [], zoe: '', ...choix};""",
         """    voix = DONNEES.voix;
    choix = {gardees: [], zoe: '', ...(JSON.parse(localStorage.getItem(CLE) || 'null') || DONNEES.choix)};""")
remplace("""    const r = await fetch('/voix/choix', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(choix)});
    if (!r.ok) throw new Error();
    $('etat').textContent = msg;""",
         """    localStorage.setItem(CLE, JSON.stringify(choix));
    $('etat').textContent = msg + ' (Gardé dans ce navigateur.)';""")
remplace("""lecteur.onerror = () => { if (joue) {""",
         """lecteur.onerror = () => { if (joue && !lecteur.src.includes('extraits/')) { lecteur.src = 'extraits/' + joue + '.mp3'; lecteur.play().catch(() => {}); return; } if (joue) {""")
remplace("""    const r = await fetch('/tts', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text: "Placez votre visage dans l'ovale.", voix: 'guide'})});
    const a = new Audio(URL.createObjectURL(await r.blob()));""",
         """    const a = new Audio(voix[0].preview);""")
remplace("joue = v.id; lecteur.src = '/voix/extrait?id=' + encodeURIComponent(v.id);", "joue = v.id; lecteur.src = v.preview;")

(dst / 'index.html').write_text(page, encoding='utf-8')

(dst / 'README.md').write_text(f"""# Les voix québécoises de Mario Paradis

Page publique pour écouter et choisir des voix à l'accent québécois de la bibliothèque ElevenLabs.

- `index.html` : la page à ouvrir (fonctionne seule, sans serveur ni clé).
- `voix.json` : les {len(voix)} voix (id ElevenLabs, id du propriétaire, nom, genre, âge, description, lien de l'extrait).
- `choix-mario.json` : les voix gardées par Mario et la voix choisie pour Zoé.

Pour utiliser une voix par l'API ElevenLabs, il faut d'abord l'ajouter au compte (« Add to my voices ») avec l'id du propriétaire et l'id de la voix. Les extraits appartiennent à leurs auteurs sur ElevenLabs.

Mis à jour le {jour}.
""", encoding='utf-8')
print('ok', len(voix), 'voix;', len(choix['gardees']), 'gardées; zoé:', choix['zoe'] or '-')
