import os
from flask import Flask, request, render_template, jsonify

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure the upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/', methods=['GET'])
def index():
    """Renders the main page with the file upload form."""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handles file upload and initiates parsing."""
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    if file and file.filename.endswith('.docx'):
        filename = file.filename # In a real app, use secure_filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        from parser import parse_document # Import the parser function
        parsed_data = parse_document(filepath)

        try:
            os.remove(filepath) # Clean up the uploaded file
        except OSError as e:
            print(f"Error deleting file {filepath}: {e}") # Log error, but continue

        if parsed_data.get("title", "").startswith("Error Parsing Document"):
             return jsonify({"error": "Failed to parse document.", "details": parsed_data.get("content")}), 500

        return jsonify({"message": "File uploaded and processed successfully", "data": parsed_data})
    else:
        return jsonify({"error": "Invalid file type. Please upload a .docx file"}), 400

if __name__ == '__main__':
    app.run(debug=True)
