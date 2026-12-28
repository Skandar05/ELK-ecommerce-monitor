# Rapport de test — API des statistiques

**Date du test :** 9 décembre 2026  
**Résultat :** 30 tests backend réussis; l’API statistiques répond avec succès pour les périodes prises en charge.

## API vérifiée

`GET /api/v1/logs/stats`

Paramètres acceptés :

| Paramètre | Valeurs | Description |
| --- | --- | --- |
| `period` | `today` (défaut), `7d`, `30d`, `custom` | Période en UTC. |
| `from` | Date ISO-8601 | Début inclusif, requis avec `to` pour une période personnalisée. |
| `to` | Date ISO-8601 | Fin inclusive, requise avec `from` pour une période personnalisée. |

Exemples :

~~~text
GET /api/v1/logs/stats?period=today
GET /api/v1/logs/stats?period=30d
GET /api/v1/logs/stats?period=custom&from=2026-12-08T00:00:00Z&to=2026-12-09T12:00:00Z
~~~

La réponse comprend les statistiques courantes et précédentes, leurs variations, les transactions par intervalle, les niveaux, les types d’événements en erreur, les services et les six événements récents. `transactions` compte les événements `event_type=payment`; `orders` compte `event_type=order`. La conversion et l’abandon sont calculés par session à partir de `status`. Les taux sont exprimés en pourcentage; une valeur est `null` si son dénominateur est nul.

`availability_rate` est une approximation calculée à partir des événements ayant `http_status` : les réponses non-5xx divisées par ces événements. Ce n’est pas une mesure d’uptime. `partial` signale que la limite de 5 000 sessions a été atteinte dans la période courante ou précédente.

## Tests automatisés

Exécutés avec le venv du backend :

~~~powershell
Set-Location App/backend
$env:PYTHON_DOTENV_DISABLED = "1"
.\venv\Scripts\python.exe -B -m unittest discover -s src/tests -v
~~~

**Résultat : 30 tests réussis.** Les huit tests dédiés aux statistiques couvrent les agrégations et variations, les périodes prédéfinies et personnalisées, les réponses sans données, la validation des dates, les erreurs Elasticsearch et la documentation OpenAPI. Les autres tests du backend restent également réussis.

## Vérification contre Elasticsearch

L’API a été exercée via le client de test Flask connecté en lecture seule à l’Elasticsearch local :

| Requête | HTTP | Logs courants | Transactions | Erreurs |
| --- | ---: | ---: | ---: | ---: |
| `period=today` | 200 | 0 | 0 | 0 |
| `period=7d` | 200 | 0 | 0 | 0 |
| `period=30d` | 200 | 0 | 0 | 0 |
| `period=custom` (8–9 décembre) | 200 | 0 | 0 | 0 |
| `period=invalid` | 422 | — | — | — |

Les séries temporelles étaient retournées avec l’intervalle attendu. Aucun document ni index n’a été créé ou modifié pendant cette vérification.

### État des données observé

Le motif interrogé par l’API et le générateur, `logs-ecom-*`, ne contient actuellement aucun document. Le cluster contient 512 documents dans `ecommerce-logs-*` (398 le 9 décembre, 30 le 8 décembre et 84 le 1er décembre), mais l’échantillon observé ne comprend que `@timestamp`, `message` et `tags`, avec le tag `_jsonparsefailure`. Ces événements bruts ne contiennent pas les champs structurés requis pour calculer commandes, niveaux, sessions, transactions ou suspicion.

Par conséquent, les `200` avec compteurs à zéro confirment le comportement sans données de l’API; ils ne signifient pas que les 512 événements bruts ont été analysés comme des événements e-commerce. Des statistiques non nulles nécessitent que les événements structurés de `script/generate_logs.py` soient correctement parsés et indexés sous `logs-ecom-*`.

## Fichiers concernés

- [Contrôleur des statistiques](../App/backend/src/controllers/LogStatsController.py)
- [Route et schémas OpenAPI](../App/backend/src/routes/LogStatsRoutes.py)
- [Enregistrement de la route](../App/backend/app.py)
- [Tests de l’API](../App/backend/src/tests/test_log_stats_api.py)
- [Générateur de logs](../script/generate_logs.py)
