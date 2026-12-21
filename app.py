"""Local Barcelona Metro route-finder website using only Python's standard library."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import json
from math import isinf
import os

from barcelona_metro_analysis import STATIONS, EDGES, graph, all_shortest_paths, route_details, analyse

ROOT = Path(__file__).resolve().parent


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False).encode('utf-8')


class MetroHandler(BaseHTTPRequestHandler):
    def send_bytes(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, data, status=200):
        self.send_bytes(json_bytes(data), 'application/json; charset=utf-8', status)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/':
            template = (ROOT / 'templates' / 'index.html').read_text(encoding='utf-8')
            options = ''.join(
                f'<option value="{i}">{name}</option>' for i, name in STATIONS.items()
            )
            template = template.replace('{{STATION_OPTIONS}}', options)
            self.send_bytes(template.encode('utf-8'), 'text/html; charset=utf-8')
            return

        if parsed.path.startswith('/static/'):
            filename = parsed.path.removeprefix('/static/')
            if '/' in filename or '..' in filename:
                self.send_json({'error': 'Not found'}, 404)
                return
            file_path = ROOT / 'static' / filename
            if not file_path.is_file():
                self.send_json({'error': 'Not found'}, 404)
                return
            content_type = 'text/css; charset=utf-8' if filename.endswith('.css') else 'text/javascript; charset=utf-8'
            self.send_bytes(file_path.read_bytes(), content_type)
            return

        if parsed.path == '/api/network':
            nodes = [{'id': i, 'name': name} for i, name in STATIONS.items()]
            edges = [{'from': u, 'to': v, 'line': line, 'minutes': minutes, 'km': km}
                     for u, v, line, minutes, km in EDGES]
            self.send_json({'nodes': nodes, 'edges': edges})
            return

        if parsed.path == '/api/route':
            params = parse_qs(parsed.query)
            try:
                source = int(params.get('from', [''])[0])
                target = int(params.get('to', [''])[0])
                metric = params.get('metric', ['time'])[0]
                if source not in STATIONS or target not in STATIONS:
                    raise ValueError
                if metric not in ('time', 'distance'):
                    self.send_json({'error': 'Choose time or distance.'}, 400)
                    return
            except (ValueError, TypeError):
                self.send_json({'error': 'Please select a valid starting station and destination.'}, 400)
                return

            weight, paths = all_shortest_paths(graph(metric=metric), source, target)
            if isinf(weight) or not paths:
                self.send_json({'error': 'No route is available between these stations.'}, 404)
                return
            details = [route_details(path) for path in paths]
            self.send_json({
                'from': STATIONS[source], 'to': STATIONS[target], 'metric': metric,
                'best_weight': round(weight, 2),
                'routes': [
                    {'stations': [{'id': i, 'name': STATIONS[i]} for i in item['path']],
                     'station_ids': item['path'], 'minutes': item['minutes'],
                     'km': item['km'], 'lines': item['lines'],
                     'transfers': item['transfers'], 'fare_eur': item['fare_eur']}
                    for item in details
                ]
            })
            return

        if parsed.path == '/api/analysis':
            result = analyse()
            self.send_json({
                'vertices': result['vertices'], 'edges': result['edges'],
                'density': round(result['density'] * 100, 1),
                'components': len(result['components']),
                'degrees': [{'id': i, 'name': STATIONS[i], 'degree': d}
                            for i, d in sorted(result['degrees'].items(), key=lambda x: (-x[1], x[0]))],
                'articulation_points': [{'id': i, 'name': STATIONS[i]} for i in result['articulation_points']],
                'bridges': [{'from': STATIONS[u], 'to': STATIONS[v]} for u, v in result['bridges']]
            })
            return

        self.send_json({'error': 'Not found'}, 404)

    def log_message(self, format, *args):
        print(f'[{self.log_date_time_string()}] {format % args}')


if __name__ == '__main__':
    host = '0.0.0.0'
    port = int(os.environ.get('PORT', '5000'))
    server = ThreadingHTTPServer((host, port), MetroHandler)
    print('Barcelona Metro Route Finder is running.')
    print(f'Listening on {host}:{port}.')
    print('Press Ctrl+C to stop the website.')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopping website...')
    finally:
        server.server_close()
