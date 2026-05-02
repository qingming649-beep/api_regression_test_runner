import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from typing import Dict, Any, List


MOCK_USERS = [
    {"id": 1, "name": "Alice Chen", "email": "alice@example.com", "role": "admin", "active": True},
    {"id": 2, "name": "Bob Wang", "email": "bob@example.com", "role": "user", "active": True},
    {"id": 3, "name": "Charlie Zhang", "email": "charlie@example.com", "role": "user", "active": False}
]

MOCK_POSTS = [
    {"id": 1, "title": "First Post", "content": "This is the first post", "author": 1},
    {"id": 2, "title": "Second Post", "content": "This is the second post", "author": 2}
]

next_post_id = 3


class MockAPIHandler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    
    def _send_json_response(self, status_code: int, data: Any, headers: Dict[str, str] = None):
        response_body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        
        headers = headers or {}
        default_headers = {
            'Content-Type': 'application/json; charset=utf-8',
            'Content-Length': str(len(response_body)),
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type, Authorization'
        }
        default_headers.update(headers)
        
        self.send_response(status_code)
        for key, value in default_headers.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(response_body)

    def do_OPTIONS(self):
        self._send_json_response(200, {})

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query_params = parse_qs(parsed.query)
        
        if path == '/users':
            self._handle_get_users(query_params)
        elif path.startswith('/users/'):
            user_id = int(path.split('/')[2])
            self._handle_get_user_by_id(user_id)
        elif path == '/posts':
            self._handle_get_posts(query_params)
        elif path == '/status':
            self._handle_get_status()
        elif path == '/health':
            self._handle_get_health()
        elif path == '/delay':
            delay_ms = int(query_params.get('ms', ['100'])[0])
            import time
            time.sleep(delay_ms / 1000.0)
            self._send_json_response(200, {"delay_ms": delay_ms, "message": "Response after delay"})
        elif path == '/error/400':
            self._send_json_response(400, {"error": "Bad Request", "message": "Invalid input data"})
        elif path == '/error/401':
            self._send_json_response(401, {"error": "Unauthorized", "message": "Authentication required"})
        elif path == '/error/404':
            self._send_json_response(404, {"error": "Not Found", "message": "Resource not found"})
        elif path == '/error/500':
            self._send_json_response(500, {"error": "Internal Server Error", "message": "Something went wrong"})
        else:
            self._send_json_response(404, {"error": "Not Found", "message": f"Path {path} not found"})

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        content_length = int(self.headers.get('Content-Length', 0))
        request_body = {}
        if content_length > 0:
            body_data = self.rfile.read(content_length)
            try:
                request_body = json.loads(body_data.decode('utf-8'))
            except json.JSONDecodeError:
                self._send_json_response(400, {"error": "Invalid JSON"})
                return
        
        if path == '/posts':
            self._handle_create_post(request_body)
        elif path == '/login':
            self._handle_login(request_body)
        elif path == '/echo':
            self._send_json_response(200, {
                "method": "POST",
                "path": path,
                "headers": dict(self.headers),
                "body": request_body
            })
        else:
            self._send_json_response(404, {"error": "Not Found"})

    def do_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        content_length = int(self.headers.get('Content-Length', 0))
        request_body = {}
        if content_length > 0:
            body_data = self.rfile.read(content_length)
            try:
                request_body = json.loads(body_data.decode('utf-8'))
            except json.JSONDecodeError:
                self._send_json_response(400, {"error": "Invalid JSON"})
                return
        
        if path.startswith('/posts/'):
            post_id = int(path.split('/')[2])
            self._handle_update_post(post_id, request_body)
        else:
            self._send_json_response(404, {"error": "Not Found"})

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        if path.startswith('/posts/'):
            post_id = int(path.split('/')[2])
            self._handle_delete_post(post_id)
        else:
            self._send_json_response(404, {"error": "Not Found"})

    def _handle_get_users(self, query_params: Dict[str, List[str]]):
        users = MOCK_USERS.copy()
        
        if 'role' in query_params:
            role = query_params['role'][0]
            users = [u for u in users if u.get('role') == role]
        
        if 'active' in query_params:
            active = query_params['active'][0].lower() == 'true'
            users = [u for u in users if u.get('active') == active]
        
        if '_limit' in query_params:
            limit = int(query_params['_limit'][0])
            users = users[:limit]
        
        self._send_json_response(200, users)

    def _handle_get_user_by_id(self, user_id: int):
        user = next((u for u in MOCK_USERS if u['id'] == user_id), None)
        if user:
            self._send_json_response(200, user)
        else:
            self._send_json_response(404, {"error": "Not Found", "message": f"User {user_id} not found"})

    def _handle_get_posts(self, query_params: Dict[str, List[str]]):
        posts = MOCK_POSTS.copy()
        
        if 'author' in query_params:
            author_id = int(query_params['author'][0])
            posts = [p for p in posts if p.get('author') == author_id]
        
        self._send_json_response(200, posts)

    def _handle_create_post(self, body: Dict[str, Any]):
        global next_post_id
        
        title = body.get('title')
        if not title:
            self._send_json_response(400, {"error": "Bad Request", "message": "Title is required"})
            return
        
        new_post = {
            "id": next_post_id,
            "title": title,
            "content": body.get('content', ''),
            "author": body.get('author', 1)
        }
        
        next_post_id += 1
        self._send_json_response(201, new_post)

    def _handle_update_post(self, post_id: int, body: Dict[str, Any]):
        post = next((p for p in MOCK_POSTS if p['id'] == post_id), None)
        if not post:
            self._send_json_response(404, {"error": "Not Found"})
            return
        
        if 'title' in body:
            post['title'] = body['title']
        if 'content' in body:
            post['content'] = body['content']
        
        self._send_json_response(200, post)

    def _handle_delete_post(self, post_id: int):
        global MOCK_POSTS
        MOCK_POSTS = [p for p in MOCK_POSTS if p['id'] != post_id]
        self._send_json_response(200, {})

    def _handle_get_status(self):
        auth_header = self.headers.get('Authorization', '')
        
        if not auth_header:
            self._send_json_response(401, {
                "status": "unauthorized",
                "message": "No token provided"
            })
            return
        
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]
            if token == 'valid-token':
                self._send_json_response(200, {
                    "status": "ok",
                    "timestamp": "2026-05-02T12:00:00Z",
                    "version": "1.0.0",
                    "user": {"id": 1, "role": "admin"}
                })
                return
        
        self._send_json_response(401, {
            "status": "unauthorized",
            "message": "Invalid token"
        })

    def _handle_get_health(self):
        self._send_json_response(200, {
            "status": "healthy",
            "database": "connected",
            "cache": "connected",
            "uptime_seconds": 3600
        })

    def _handle_login(self, body: Dict[str, Any]):
        username = body.get('username')
        password = body.get('password')
        
        if username == 'admin' and password == 'secret':
            self._send_json_response(200, {
                "success": True,
                "token": "valid-token",
                "user": {"id": 1, "username": "admin", "role": "admin"}
            })
        else:
            self._send_json_response(401, {
                "success": False,
                "message": "Invalid credentials"
            })

    def log_message(self, format, *args):
        pass


class MockServer:
    def __init__(self, host: str = 'localhost', port: int = 8080):
        self.host = host
        self.port = port
        self.server = None
        self.server_thread = None

    def start(self) -> str:
        self.server = HTTPServer((self.host, self.port), MockAPIHandler)
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()
        return f"http://{self.host}:{self.port}"

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()


def run_standalone():
    host = 'localhost'
    port = 8080
    print(f"Starting Mock API Server on http://{host}:{port}")
    print("Available endpoints:")
    print("  GET  /users           - List all users (supports ?role=xxx&active=true&_limit=N)")
    print("  GET  /users/:id       - Get user by ID")
    print("  GET  /posts           - List all posts")
    print("  POST /posts           - Create a post")
    print("  PUT  /posts/:id       - Update a post")
    print("  DELETE /posts/:id     - Delete a post")
    print("  GET  /status          - Check auth status (requires Authorization: Bearer valid-token)")
    print("  GET  /health          - Health check")
    print("  POST /login           - Login (username: admin, password: secret)")
    print("  GET  /delay?ms=500    - Delayed response")
    print("  GET  /error/400       - Return 400 error")
    print("  GET  /error/401       - Return 401 error")
    print("  GET  /error/404       - Return 404 error")
    print("  GET  /error/500       - Return 500 error")
    print("  POST /echo            - Echo request body")
    print("\nPress Ctrl+C to stop...")
    
    server = HTTPServer((host, port), MockAPIHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


if __name__ == '__main__':
    run_standalone()
