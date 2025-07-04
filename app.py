from flask import Flask, render_template, url_for
import os

app = Flask(__name__)

# --- Configuration for Prototypes ---
# Store relative paths for CSS files. url_for will be used in templates.
PROTOTYPE_DIR = "prototypes"  # Relative to 'templates' folder
CSS_PROTOTYPE_DIR = "css/prototypes" # Relative to 'static' folder

PROTOTYPE_INFO = {
    "email_app": {
        "id": "email_app",
        "name": "Email Application",
        "description": "A simplified interface for a typical email client, featuring a multi-column layout for folders, message lists, and content viewing.",
        "template_file": f"{PROTOTYPE_DIR}/email_app.html",
        "css_files": [f"{CSS_PROTOTYPE_DIR}/email_app.css"] if os.path.exists(f"static/{CSS_PROTOTYPE_DIR}/email_app.css") else []
    },
    "kanban_app": {
        "id": "kanban_app",
        "name": "Kanban Board",
        "description": "A task management interface using a Kanban board metaphor, with columns for different stages and draggable cards for tasks.",
        "template_file": f"{PROTOTYPE_DIR}/kanban_app.html",
        "css_files": [f"{CSS_PROTOTYPE_DIR}/kanban_app.css"] if os.path.exists(f"static/{CSS_PROTOTYPE_DIR}/kanban_app.css") else []
    },
    "file_manager_app": {
        "id": "file_manager_app",
        "name": "File Manager",
        "description": "An interface for browsing and managing files and folders, similar to Google Drive or Dropbox, featuring a sidebar navigation and a main file listing area.",
        "template_file": f"{PROTOTYPE_DIR}/file_manager_app.html",
        "css_files": [f"{CSS_PROTOTYPE_DIR}/file_manager_app.css"] if os.path.exists(f"static/{CSS_PROTOTYPE_DIR}/file_manager_app.css") else []
    },
    "admin_dashboard": {
        "id": "admin_dashboard",
        "name": "Admin Dashboard",
        "description": "A common layout for web application backends, including a sidebar for navigation, a top bar, and a main content area for stats and widgets.",
        "template_file": f"{PROTOTYPE_DIR}/admin_dashboard.html",
        "css_files": [f"{CSS_PROTOTYPE_DIR}/admin_dashboard.css"] if os.path.exists(f"static/{CSS_PROTOTYPE_DIR}/admin_dashboard.css") else []
    }
    # Add more prototypes here
}

@app.route('/')
def index():
    # Sort prototypes by name for consistent ordering
    sorted_prototypes = sorted(PROTOTYPE_INFO.values(), key=lambda p: p['name'])
    return render_template('index.html', prototypes=sorted_prototypes, app_title="Web App Interface Prototypes")

@app.route('/prototype/<prototype_id>')
def show_prototype(prototype_id):
    prototype_data = PROTOTYPE_INFO.get(prototype_id)
    if not prototype_data:
        return "Prototype not found", 404

    # The template_file path is already relative to the 'templates' folder.
    # css_files are relative to the 'static' folder.
    return render_template('prototype_detail_wrapper.html',
                           prototype_info=prototype_data,
                           app_title=prototype_data['name'])

if __name__ == '__main__':
    app.run(debug=True, port=5001)
