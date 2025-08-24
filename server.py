#!/usr/bin/env python3
import http.server
import socketserver
import json
import urllib.parse
import os
import subprocess
import datetime

PORT = 8000

class GraphHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path == '/graph':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode('utf-8'))
                print("Received graph data:")
                print(json.dumps(data, indent=2))
                
                # Create timestamped directory name
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                project_dir = f"generated-project-{timestamp}"
                
                # Send response immediately to avoid timeout
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                response_data = {
                    "status": "success", 
                    "project_dir": project_dir,
                    "message": "Generating git project, check inside repo directory for generated project"
                }
                self.wfile.write(json.dumps(response_data).encode())
                self.wfile.flush()  # Flush to ensure immediate response
                
                # Now do all the work in background
                print(f"Creating project directory: {project_dir}")
                os.makedirs(project_dir, exist_ok=True)
                
                # Change to project directory and git init
                original_dir = os.getcwd()
                os.chdir(project_dir)
                
                try:
                    # Initialize git repository
                    subprocess.run(['git', 'init'], check=True)
                    print("Git repository initialized")
                    
                    # Create initial README to avoid empty repo issues
                    with open('README.md', 'w') as f:
                        f.write(f"# Generated Project {timestamp}\n\nThis repository was generated from graph paint data.\n")
                    
                    subprocess.run(['git', 'add', 'README.md'], check=True)
                    subprocess.run(['git', 'commit', '-m', 'Initial commit'], check=True)
                    
                    # Sort dates to commit in chronological order
                    sorted_dates = sorted(data.items())
                    
                    for date_str, intensity in sorted_dates:
                        print(f"Processing {date_str} with intensity {intensity}")
                        
                        # Parse date and set to noon
                        date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d")
                        commit_datetime = date_obj.replace(hour=12, minute=0, second=0)
                        
                        # Create the specified number of commits for this date
                        for i in range(intensity):
                            # Create or modify a file to make a meaningful commit
                            log_file = 'activity.log'
                            with open(log_file, 'a') as f:
                                f.write(f"{commit_datetime.isoformat()} - Activity {i+1}\n")
                            
                            subprocess.run(['git', 'add', log_file], check=True)
                            
                            # Set commit date and time
                            env = os.environ.copy()
                            env['GIT_AUTHOR_DATE'] = commit_datetime.isoformat()
                            env['GIT_COMMITTER_DATE'] = commit_datetime.isoformat()
                            
                            commit_msg = f"Activity on {date_str} ({i+1}/{intensity})"
                            subprocess.run(['git', 'commit', '-m', commit_msg], 
                                         env=env, check=True)
                            
                            print(f"  Created commit {i+1}/{intensity}")
                    
                    print(f"Successfully created {sum(data.values())} commits in {project_dir}")
                    
                except subprocess.CalledProcessError as e:
                    print(f"Git command failed: {e}")
                finally:
                    # Return to original directory
                    os.chdir(original_dir)
                
            except json.JSONDecodeError:
                self.send_error_response(400, "Invalid JSON")
            except Exception as e:
                print(f"Error: {e}")
                self.send_error_response(500, str(e))
        else:
            self.send_response(404)
            self.end_headers()
    
    def send_error_response(self, code, message):
        self.send_response(code)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"error": message}).encode())

with socketserver.TCPServer(("", PORT), GraphHandler) as httpd:
    print(f"Server running at http://localhost:{PORT}/")
    httpd.serve_forever()