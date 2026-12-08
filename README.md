# Simon Online
Transformer le classique jeu du Simon en une compétition multijoueur en ligne fluide, portée par une application web temps réel s'appuyant sur Django Channels, Redis et Celery.

Slides : [docs/Soutenance Simon Online](./docs/Soutenance_Simon_Online.pdf)

## Lancer le projet
```
git clone https://github.com/Taha-130/Le-jeu-de-Simon.git && cd Le-jeu-de-Simon && ./run.sh
```

## Compte par défaut 

Username: admin

Password: projetinfo1A

## Roadmap 
MVP :
- [x] 4 joueurs maximum par partie, qui jouent tour à tour
- [x] émission de sons correspondant à chaque couleur
- [x] élimination si mauvaise séquence reproduite
- [x] chronomètre à chaque tour avec élimination si temps écoulé
- [x] score de chaque joueur qui augmente plus la séquence devient longue
- [x] création de parties privées accessibles par partage de code de partie
- [x] création de parties publiques accessibles à tous
- [x] lobbys de 4 joueurs maximum en attente du lancement de la partie
- [x] connexion authentification des utilisateurs sur le site web
- [x] compte personnel avec meileurs scores enregistrés visibles en public
- [x] leaderboard avec classement des meilleurs joueurs inscrits sur le site

Lots supplémentaires :
- [ ] système de notifications 
- [ ] mode de jeu solo classique
- [ ] mode spectateur de parties publiques
- [ ] mode de jeu hardcore avec 16 couleurs

## Modèle de données

**Modèles spécialement dédiés à l'application Simon Online :**
![Graphe de Lobby](docs/models_lobby.png)

**Graphe complet avec tous les modèles Django présents :**
![Graphe de tous les modèles](docs/all_models.png)
