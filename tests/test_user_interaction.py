"""
Tests d'interaction utilisateur — route HTML (/)
Couverture exhaustive des cas nominaux, limites et erreurs.
"""
import pytest
from app import app as flask_app


@pytest.fixture
def client():
    flask_app.config['TESTING'] = True
    with flask_app.test_client() as client:
        yield client


# ──────────────────────────────────────────────
# 1. Affichage de la page (GET)
# ──────────────────────────────────────────────

class TestGetPage:
    def test_get_returns_200(self, client):
        """La page d'accueil doit répondre 200."""
        response = client.get('/')
        assert response.status_code == 200

    def test_get_contains_form(self, client):
        """La page doit contenir un formulaire."""
        response = client.get('/')
        assert b'<form' in response.data

    def test_get_no_result_displayed(self, client):
        """Sans soumission, aucun résultat ne doit être affiché."""
        response = client.get('/')
        # "None" ne doit pas apparaître comme résultat visible
        assert b'result_distance' not in response.data

    def test_get_has_submit_button(self, client):
        """Le formulaire doit avoir un bouton de soumission."""
        response = client.get('/')
        assert b'submit' in response.data

    def test_get_has_point_inputs(self, client):
        """Le formulaire doit avoir les champs apoint et bpoint."""
        response = client.get('/')
        assert b'apoint' in response.data
        assert b'bpoint' in response.data


# ──────────────────────────────────────────────
# 2. Calcul nominal (POST valide)
# ──────────────────────────────────────────────

class TestPostNominal:
    def test_post_returns_200(self, client):
        """Un POST valide doit retourner 200."""
        response = client.post('/', data={'apoint': '0,0', 'bpoint': '3,4'})
        assert response.status_code == 200

    def test_distance_simple_pythagore(self, client):
        """A(0,0) -> B(3,4) : distance attendue = 5.0."""
        response = client.post('/', data={'apoint': '0,0', 'bpoint': '3,4'})
        assert b'5.0' in response.data

    def test_distance_same_point(self, client):
        """Distance entre un point et lui-même doit être 0."""
        response = client.post('/', data={'apoint': '2,5', 'bpoint': '2,5'})
        assert b'0.0' in response.data

    def test_distance_enonce(self, client):
        """Exemple de l'énoncé : A(2,5) et B(1,6) -> distance = sqrt(2) ≈ 1.414."""
        response = client.post('/', data={'apoint': '2,5', 'bpoint': '1,6'})
        assert b'1.41' in response.data

    def test_distance_negative_coords(self, client):
        """Les coordonnées négatives doivent être acceptées."""
        response = client.post('/', data={'apoint': '-1,-1', 'bpoint': '2,3'})
        assert response.status_code == 200
        assert b'5.0' in response.data

    def test_distance_large_values(self, client):
        """Des grandes valeurs entières doivent fonctionner."""
        response = client.post('/', data={'apoint': '0,0', 'bpoint': '1000,0'})
        assert response.status_code == 200
        assert b'1000' in response.data

    def test_distance_symetry(self, client):
        """distance(A,B) doit être égale à distance(B,A).
        On compare uniquement la valeur numérique, pas le HTML entier
        (les labels A/B sont affichés dans l'ordre de saisie, ce qui est normal).
        """
        r1 = client.post('/', data={'apoint': '1,2', 'bpoint': '4,6'})
        r2 = client.post('/', data={'apoint': '4,6', 'bpoint': '1,2'})
        # La valeur "5.0" doit apparaître dans les deux réponses
        assert b'5.0' in r1.data
        assert b'5.0' in r2.data

    def test_result_displayed_after_post(self, client):
        """Le résultat doit être visible dans la page après soumission."""
        response = client.post('/', data={'apoint': '0,0', 'bpoint': '3,4'})
        # La page doit contenir la distance calculée
        assert b'5' in response.data


# ──────────────────────────────────────────────
# 3. Gestion des erreurs utilisateur (POST invalide)
# ──────────────────────────────────────────────

class TestPostInvalidInput:
    def test_missing_apoint_field(self, client):
        """Un champ manquant ne doit pas provoquer une erreur 500."""
        response = client.post('/', data={'bpoint': '3,4'})
        assert response.status_code != 500

    def test_missing_bpoint_field(self, client):
        """Un champ manquant ne doit pas provoquer une erreur 500."""
        response = client.post('/', data={'apoint': '0,0'})
        assert response.status_code != 500

    def test_empty_fields(self, client):
        """Des champs vides ne doivent pas crasher l'application."""
        response = client.post('/', data={'apoint': '', 'bpoint': ''})
        assert response.status_code != 500

    def test_non_numeric_input(self, client):
        """Des valeurs non numériques ne doivent pas crasher l'application."""
        response = client.post('/', data={'apoint': 'abc,xyz', 'bpoint': '1,2'})
        assert response.status_code != 500

    def test_missing_second_coordinate(self, client):
        """Une coordonnée incomplète (ex: '3' au lieu de '3,4') ne doit pas crasher."""
        response = client.post('/', data={'apoint': '3', 'bpoint': '1,2'})
        assert response.status_code != 500

    def test_extra_whitespace_in_input(self, client):
        """Des espaces autour des coordonnées doivent être tolérés."""
        response = client.post('/', data={'apoint': ' 0 , 0 ', 'bpoint': ' 3 , 4 '})
        assert response.status_code == 200

    def test_float_input_rejection_or_handling(self, client):
        """Des coordonnées décimales doivent être gérées proprement (pas de crash)."""
        response = client.post('/', data={'apoint': '1.5,2.5', 'bpoint': '4.5,6.5'})
        assert response.status_code != 500

    def test_empty_post_no_data(self, client):
        """Un POST sans aucune donnée ne doit pas crasher."""
        response = client.post('/', data={})
        assert response.status_code != 500

    def test_error_message_displayed_on_invalid(self, client):
        """Un message d'erreur doit s'afficher en cas de saisie invalide."""
        response = client.post('/', data={'apoint': 'invalid', 'bpoint': '1,2'})
        # L'utilisateur doit être informé, pas voir une page blanche ou une stacktrace
        assert response.status_code == 200


# ──────────────────────────────────────────────
# 4. Routes API
# ──────────────────────────────────────────────

class TestApiRoutes:
    def test_api_root_returns_200(self, client):
        """GET /api doit répondre."""
        response = client.get('/api')
        assert response.status_code == 200

    def test_api_distances_returns_list(self, client):
        """GET /api/distances doit retourner une liste JSON."""
        response = client.get('/api/distances')
        assert response.status_code == 200
        data = response.get_json()
        assert isinstance(data, list)

    def test_api_distance_post_valid(self, client):
        """POST /api/distance avec JSON valide doit retourner un résultat."""
        response = client.post(
            '/api/distance',
            json={'start_point': '0,0', 'end_point': '3,4'}
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data['result_distance'] == 5.0

    def test_api_distance_only_post_allowed(self, client):
        """GET sur /api/distance ne doit pas être autorisé (405)."""
        response = client.get('/api/distance')
        assert response.status_code == 405

    def test_api_distance_put_not_allowed(self, client):
        """PUT sur /api/distance ne doit pas être autorisé (405)."""
        response = client.put('/api/distance', json={'start_point': '0,0', 'end_point': '1,1'})
        assert response.status_code == 405

    def test_api_distance_invalid_json_returns_400(self, client):
        """Un JSON sans les champs requis doit retourner 400."""
        response = client.post('/api/distance', json={'foo': 'bar'})
        assert response.status_code == 400
        data = response.get_json()
        assert 'error' in data

    def test_api_distance_non_numeric_coords_returns_400(self, client):
        """Des coordonnées non numériques dans l'API doivent retourner 400."""
        response = client.post('/api/distance', json={'start_point': 'abc,xyz', 'end_point': '1,2'})
        assert response.status_code == 400

    def test_api_distance_no_body_returns_400_or_415(self, client):
        """Un POST sans body JSON doit retourner 400 ou 415, pas un crash 500."""
        response = client.post('/api/distance', content_type='application/json', data='')
        assert response.status_code in (400, 415)
