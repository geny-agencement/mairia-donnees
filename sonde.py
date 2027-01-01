import sys, os; sys.path.insert(0, 'scripts'); import collectes as C
os.makedirs('sortie/brut', exist_ok=True)
for n in ('gallardon_centre_ville', 'gallardon_secteur_1', 'nogent_le_roi_centre_ville', 'nogent_le_roi_secteur_1_senantes_hameau_de_chenicourt', 'nogent_le_roi_zone_industrielle_zone_du_quai_rue_max_cousin_vaubrun'):
    b = C.lire(f'https://www.porteseureliennesidf.fr/Medias/service_collecte/2027/{n}.pdf'); b and open(f'sortie/brut/{n}.pdf', 'wb').write(b); print('OK', n, len(b or b''))
