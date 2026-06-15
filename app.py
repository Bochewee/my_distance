from flask import Flask, request, render_template
from math import sqrt
from datetime import datetime

app = Flask('my_distance')

distances = []


def parse_point(raw: str) -> tuple[int, int]:
    """Parse une chaîne 'x,y' et retourne un tuple (x, y) d'entiers."""
    parts = raw.strip().split(',')
    if len(parts) < 2:
        raise ValueError(f"Format invalide : '{raw}'. Attendu : 'x,y'")
    return (int(parts[0].strip()), int(parts[1].strip()))


def calculate_distance(start: tuple, end: tuple) -> float:
    """Calcule la distance euclidienne entre deux points 2D."""
    return sqrt((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2)


@app.route('/', methods=['GET', 'POST'])
def html_calculate():
    if request.method == 'GET':
        return render_template('index.html', result=None, error=None)

    # POST : calcul de la distance
    error = None
    result = None
    try:
        start_point = parse_point(request.form['apoint'])
        end_point = parse_point(request.form['bpoint'])
        distance = calculate_distance(start_point, end_point)
        result = {
            'requested_at': datetime.now(),
            'result_distance': distance,
            'start_point': start_point,
            'end_point': end_point,
        }
        distances.append(result)
    except (ValueError, KeyError) as e:
        error = f"Saisie invalide : {e}. Veuillez entrer des coordonnées au format 'x,y'."

    return render_template('index.html', result=result, error=error)


@app.route('/api', methods=['GET'])
def api_index():
    return {}


@app.route('/api/distances', methods=['GET'])
def already_calculated():
    return [
        {
            'requested_at': x['requested_at'],
            'result_distance': x['result_distance'],
            'start_point': x['start_point'],
            'end_point': x['end_point'],
        }
        for x in distances
    ]


@app.route('/api/distance', methods=['POST'])
def api_calculate():
    try:
        start_point = parse_point(request.json['start_point'])
        end_point = parse_point(request.json['end_point'])
        distance = calculate_distance(start_point, end_point)
        result = {
            'requested_at': datetime.now(),
            'result_distance': distance,
            'start_point': start_point,
            'end_point': end_point,
        }
        distances.append(result)
        return result
    except (ValueError, KeyError, TypeError) as e:
        return {'error': str(e)}, 400
