"""Private local topological memory. No patient names or network calls."""
import heapq
import os
from pathlib import Path
import sqlite3


class MapStore:
    def __init__(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(path)
        os.chmod(path, 0o600)
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS nodes(id TEXT PRIMARY KEY, landmark TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS edges(src TEXT, dst TEXT, seconds REAL, action TEXT,
          validated INTEGER NOT NULL DEFAULT 0, blocked INTEGER NOT NULL DEFAULT 0,
          PRIMARY KEY(src,dst));
        CREATE TABLE IF NOT EXISTS beds(id TEXT PRIMARY KEY, node TEXT NOT NULL,
          family TEXT NOT NULL, tag INTEGER NOT NULL, size_m REAL NOT NULL,
          UNIQUE(family,tag));
        CREATE TABLE IF NOT EXISTS inspected(mission TEXT, node TEXT,
          PRIMARY KEY(mission,node));
        ''')

    def teach_node(self, node, landmark):
        if not node or not landmark:
            raise ValueError('Node and visual landmark required')
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO nodes VALUES(?,?)', (node, str(landmark)))

    def teach_edge(self, src, dst, seconds, action, *, validated=False):
        if src == dst or not 0 < seconds <= 10 or action not in ('forward', 'left', 'right'):
            raise ValueError('Teach short, directed route segments')
        if not all(self.db.execute('SELECT 1 FROM nodes WHERE id=?', (n,)).fetchone() for n in (src,dst)):
            raise ValueError('Teach both landmarks first')
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO edges VALUES(?,?,?,?,?,0)',
                            (src, dst, seconds, action, int(validated)))

    def assign_bed(self, bed, node, family, tag, size_m):
        if family not in ('DICT_4X4_50', 'tag36h11') or type(tag) is not int or not 0 <= tag < (50 if family == 'DICT_4X4_50' else 587):
            raise ValueError('Unsupported marker identity')
        if not .01 <= size_m <= 1 or not self.db.execute('SELECT 1 FROM nodes WHERE id=?', (node,)).fetchone():
            raise ValueError('Measured marker size and taught node required')
        with self.db:
            self.db.execute('''INSERT INTO beds VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
              node=excluded.node,family=excluded.family,tag=excluded.tag,size_m=excluded.size_m''', (bed,node,family,tag,size_m))

    def bed(self, bed):
        row = self.db.execute('SELECT node,family,tag,size_m FROM beds WHERE id=?', (bed,)).fetchone()
        if not row:
            raise ValueError('Bed not assigned to a unique marker')
        return dict(zip(('node','family','tag','size_m'), row))

    def route(self, src, dst):
        queue, best = [(0, src, [])], {}
        while queue:
            cost, node, path = heapq.heappop(queue)
            if node in best:
                continue
            best[node] = cost
            if node == dst:
                return path
            for target, seconds, action in self.db.execute(
                    'SELECT dst,seconds,action FROM edges WHERE src=? AND validated=1 AND blocked=0 ORDER BY dst', (node,)):
                heapq.heappush(queue, (cost+seconds, target, path+[dict(src=node,dst=target,seconds=seconds,action=action)]))
        return None

    def inspect(self, mission, node):
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO inspected VALUES(?,?)', (mission,node))

    def next_search(self, mission, current, preferred=None):
        """Nearest uninspected reachable taught viewpoint, with bed-node priority."""
        candidates = []
        for (node,) in self.db.execute('SELECT id FROM nodes WHERE id NOT IN (SELECT node FROM inspected WHERE mission=?) ORDER BY id', (mission,)):
            route = self.route(current, node)
            if route is not None:
                candidates.append((0 if node == preferred else 1, sum(e['seconds'] for e in route), node))
        return min(candidates)[2] if candidates else None

    def block(self, src, dst):
        with self.db:
            self.db.execute('UPDATE edges SET blocked=1 WHERE src=? AND dst=?', (src,dst))

    def landmarks(self):
        return dict(self.db.execute('SELECT id,landmark FROM nodes ORDER BY id'))

    def close(self):
        self.db.close()
