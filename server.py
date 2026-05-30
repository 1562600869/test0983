import sqlite3
import json
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime, date
import os

DB_PATH = 'dragonboat.db'
PORT = 6274

VALID_POSITIONS = {'鼓手', '舵手', '桡手'}
VALID_INTENSITIES = {'轻松', '中等', '高强度'}
VALID_DISTANCES = {'200m', '500m', '1000m'}
VALID_AWARDS = {'冠军', '亚军', '季军', '参与'}

def validate_enum(value, valid_set, field_name):
    if value not in valid_set:
        raise ValueError(f'{field_name}必须是以下值之一: {", ".join(sorted(valid_set))}')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nickname TEXT NOT NULL,
        position TEXT NOT NULL,
        join_date TEXT NOT NULL,
        contact TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS training_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        date TEXT NOT NULL,
        duration REAL NOT NULL,
        intensity TEXT NOT NULL
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS training_attendance (
        training_id INTEGER,
        member_id INTEGER,
        PRIMARY KEY (training_id, member_id),
        FOREIGN KEY (training_id) REFERENCES training_records(id),
        FOREIGN KEY (member_id) REFERENCES members(id)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS race_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_name TEXT NOT NULL,
        date TEXT NOT NULL,
        distance TEXT NOT NULL,
        result_seconds REAL NOT NULL,
        award TEXT NOT NULL
    )''')
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def send_error_json(self, message, status=400):
        self.send_json({'error': message}, status)

    def read_body(self):
        length = int(self.headers.get('Content-Length', 0))
        if length == 0:
            return None
        body = self.rfile.read(length).decode('utf-8')
        return json.loads(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == '/' or path == '/index.html':
            self.serve_file('index.html', 'text/html; charset=utf-8')
        elif path == '/app.js':
            self.serve_file('app.js', 'application/javascript; charset=utf-8')
        elif path == '/api/members':
            self.get_members()
        elif path == '/api/trainings':
            self.get_trainings()
        elif path == '/api/races':
            self.get_races()
        elif path.startswith('/api/statistics/attendance/'):
            member_id = path.split('/')[-1]
            self.get_member_attendance(member_id)
        elif path == '/api/statistics/top-attendance':
            self.get_top_attendance()
        else:
            self.send_error_json('Not Found', 404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            if path == '/api/members':
                self.create_member()
            elif path == '/api/trainings':
                self.create_training()
            elif path == '/api/races':
                self.create_race()
            else:
                self.send_error_json('Not Found', 404)
        except Exception as e:
            self.send_error_json(str(e), 500)

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            if path.startswith('/api/members/'):
                member_id = path.split('/')[-1]
                self.update_member(member_id)
            else:
                self.send_error_json('Not Found', 404)
        except Exception as e:
            self.send_error_json(str(e), 500)

    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        try:
            if path.startswith('/api/members/'):
                member_id = path.split('/')[-1]
                self.delete_member(member_id)
            elif path.startswith('/api/trainings/'):
                training_id = path.split('/')[-1]
                self.delete_training(training_id)
            elif path.startswith('/api/races/'):
                race_id = path.split('/')[-1]
                self.delete_race(race_id)
            else:
                self.send_error_json('Not Found', 404)
        except Exception as e:
            self.send_error_json(str(e), 500)

    def serve_file(self, filename, content_type):
        if not os.path.exists(filename):
            self.send_error_json('File Not Found', 404)
            return
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.end_headers()
        with open(filename, 'rb') as f:
            self.wfile.write(f.read())

    def get_members(self):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM members ORDER BY id DESC')
        members = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(members)

    def create_member(self):
        data = self.read_body()
        if not data:
            self.send_error_json('缺少数据')
            return
        required = ['nickname', 'position', 'join_date']
        for field in required:
            if field not in data or not data[field]:
                self.send_error_json(f'缺少字段: {field}')
                return
        try:
            validate_enum(data['position'], VALID_POSITIONS, '位置')
        except ValueError as e:
            self.send_error_json(str(e))
            return
        conn = get_db()
        c = conn.cursor()
        c.execute('INSERT INTO members (nickname, position, join_date, contact) VALUES (?, ?, ?, ?)',
                  (data['nickname'], data['position'], data['join_date'], data.get('contact', '')))
        conn.commit()
        member_id = c.lastrowid
        c.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        member = dict(c.fetchone())
        conn.close()
        self.send_json(member, 201)

    def update_member(self, member_id):
        data = self.read_body()
        if not data:
            self.send_error_json('缺少数据')
            return
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT id FROM members WHERE id = ?', (member_id,))
        if not c.fetchone():
            conn.close()
            self.send_error_json('队员不存在', 404)
            return
        if 'position' in data:
            try:
                validate_enum(data['position'], VALID_POSITIONS, '位置')
            except ValueError as e:
                conn.close()
                self.send_error_json(str(e))
                return
        fields = []
        values = []
        for field in ['nickname', 'position', 'join_date', 'contact']:
            if field in data:
                fields.append(f'{field} = ?')
                values.append(data[field])
        values.append(member_id)
        c.execute(f'UPDATE members SET {", ".join(fields)} WHERE id = ?', values)
        conn.commit()
        c.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        member = dict(c.fetchone())
        conn.close()
        self.send_json(member)

    def delete_member(self, member_id):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT id FROM members WHERE id = ?', (member_id,))
        if not c.fetchone():
            conn.close()
            self.send_error_json('队员不存在', 404)
            return
        c.execute('DELETE FROM training_attendance WHERE member_id = ?', (member_id,))
        c.execute('DELETE FROM members WHERE id = ?', (member_id,))
        conn.commit()
        conn.close()
        self.send_json({'message': '删除成功'})

    def get_trainings(self):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM training_records ORDER BY date DESC')
        trainings = [dict(row) for row in c.fetchall()]
        for t in trainings:
            c.execute('''SELECT m.* FROM members m
                        JOIN training_attendance ta ON m.id = ta.member_id
                        WHERE ta.training_id = ?''', (t['id'],))
            t['attendees'] = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(trainings)

    def create_training(self):
        data = self.read_body()
        if not data:
            self.send_error_json('缺少数据')
            return
        required = ['date', 'duration', 'intensity']
        for field in required:
            if field not in data or data[field] is None:
                self.send_error_json(f'缺少字段: {field}')
                return
        try:
            validate_enum(data['intensity'], VALID_INTENSITIES, '强度')
        except ValueError as e:
            self.send_error_json(str(e))
            return
        try:
            duration = float(data['duration'])
            if duration <= 0:
                raise ValueError()
        except (ValueError, TypeError):
            self.send_error_json('训练时长必须是正数')
            return
        conn = get_db()
        c = conn.cursor()
        c.execute('INSERT INTO training_records (date, duration, intensity) VALUES (?, ?, ?)',
                  (data['date'], data['duration'], data['intensity']))
        training_id = c.lastrowid
        attendees = data.get('attendees', [])
        for member_id in attendees:
            c.execute('INSERT OR IGNORE INTO training_attendance (training_id, member_id) VALUES (?, ?)',
                      (training_id, member_id))
        conn.commit()
        c.execute('SELECT * FROM training_records WHERE id = ?', (training_id,))
        training = dict(c.fetchone())
        c.execute('''SELECT m.* FROM members m
                    JOIN training_attendance ta ON m.id = ta.member_id
                    WHERE ta.training_id = ?''', (training_id,))
        training['attendees'] = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(training, 201)

    def delete_training(self, training_id):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT id FROM training_records WHERE id = ?', (training_id,))
        if not c.fetchone():
            conn.close()
            self.send_error_json('训练记录不存在', 404)
            return
        c.execute('DELETE FROM training_attendance WHERE training_id = ?', (training_id,))
        c.execute('DELETE FROM training_records WHERE id = ?', (training_id,))
        conn.commit()
        conn.close()
        self.send_json({'message': '删除成功'})

    def get_races(self):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM race_records ORDER BY date DESC')
        races = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(races)

    def create_race(self):
        data = self.read_body()
        if not data:
            self.send_error_json('缺少数据')
            return
        required = ['event_name', 'date', 'distance', 'result_seconds', 'award']
        for field in required:
            if field not in data or data[field] is None:
                self.send_error_json(f'缺少字段: {field}')
                return
        try:
            validate_enum(data['distance'], VALID_DISTANCES, '距离')
            validate_enum(data['award'], VALID_AWARDS, '获奖情况')
        except ValueError as e:
            self.send_error_json(str(e))
            return
        conn = get_db()
        c = conn.cursor()
        c.execute('INSERT INTO race_records (event_name, date, distance, result_seconds, award) VALUES (?, ?, ?, ?, ?)',
                  (data['event_name'], data['date'], data['distance'], data['result_seconds'], data['award']))
        conn.commit()
        race_id = c.lastrowid
        c.execute('SELECT * FROM race_records WHERE id = ?', (race_id,))
        race = dict(c.fetchone())
        conn.close()
        self.send_json(race, 201)

    def delete_race(self, race_id):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT id FROM race_records WHERE id = ?', (race_id,))
        if not c.fetchone():
            conn.close()
            self.send_error_json('比赛记录不存在', 404)
            return
        c.execute('DELETE FROM race_records WHERE id = ?', (race_id,))
        conn.commit()
        conn.close()
        self.send_json({'message': '删除成功'})

    def get_member_attendance(self, member_id):
        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT * FROM members WHERE id = ?', (member_id,))
        member = c.fetchone()
        if not member:
            conn.close()
            self.send_error_json('队员不存在', 404)
            return
        c.execute('SELECT COUNT(*) FROM training_records')
        total = c.fetchone()[0]
        if total == 0:
            conn.close()
            self.send_json({
                'member_id': member_id,
                'nickname': member['nickname'],
                'total_trainings': 0,
                'attended': 0,
                'attendance_rate': 0,
                'message': '暂无训练记录'
            })
            return
        c.execute('SELECT COUNT(*) FROM training_attendance WHERE member_id = ?', (member_id,))
        attended = c.fetchone()[0]
        rate = (attended / total * 100) if total > 0 else 0
        conn.close()
        self.send_json({
            'member_id': member_id,
            'nickname': member['nickname'],
            'total_trainings': total,
            'attended': attended,
            'attendance_rate': round(rate, 2)
        })

    def get_top_attendance(self):
        now = date.today()
        quarter_start_month = ((now.month - 1) // 3) * 3 + 1
        quarter_start = date(now.year, quarter_start_month, 1)
        quarter_start_str = quarter_start.isoformat()

        conn = get_db()
        c = conn.cursor()
        c.execute('SELECT COUNT(*) FROM training_records WHERE date >= ?', (quarter_start_str,))
        total = c.fetchone()[0]

        c.execute('''SELECT m.id, m.nickname, COUNT(ta.training_id) as attended
                    FROM members m
                    LEFT JOIN training_attendance ta ON m.id = ta.member_id
                    LEFT JOIN training_records t ON ta.training_id = t.id
                    WHERE t.date >= ? OR t.date IS NULL
                    GROUP BY m.id
                    ORDER BY attended DESC, m.id ASC
                    LIMIT 5''', (quarter_start_str,))
        top = []
        for row in c.fetchall():
            attended = row['attended'] or 0
            rate = (attended / total * 100) if total > 0 else 0
            top.append({
                'member_id': row['id'],
                'nickname': row['nickname'],
                'attended': attended,
                'total_in_quarter': total,
                'attendance_rate': round(rate, 2)
            })
        conn.close()
        self.send_json({'quarter_start': quarter_start_str, 'top_members': top})

    def log_message(self, format, *args):
        pass

def main():
    init_db()
    server = HTTPServer(('localhost', PORT), Handler)
    print(f'龙舟队管理系统已启动: http://localhost:{PORT}')
    server.serve_forever()

if __name__ == '__main__':
    main()
