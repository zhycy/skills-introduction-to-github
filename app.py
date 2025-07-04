# Flask App will go here
import os
from flask import Flask, request, render_template, send_from_directory, flash, redirect, url_for
from werkzeug.utils import secure_filename
import pypandoc
import uuid

UPLOAD_FOLDER = 'uploads'
OUTPUT_FOLDER = 'outputs'
ALLOWED_EXTENSIONS = {'md'}

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER
app.config['SECRET_KEY'] = os.urandom(24) # Needed for flash messages

# Ensure the upload and output directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/', methods=['GET', 'POST'])
def upload_file():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            # Use a unique ID for the input file to avoid conflicts
            unique_id = str(uuid.uuid4())
            input_md_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{unique_id}_{filename}")
            file.save(input_md_path)

            output_docx_filename = f"{unique_id}_{os.path.splitext(filename)[0]}.docx"
            output_docx_path = os.path.join(app.config['OUTPUT_FOLDER'], output_docx_filename)

            try:
                # Convert markdown to docx using pypandoc
                pypandoc.convert_file(input_md_path, 'docx', outputfile=output_docx_path, extra_args=['--standalone'])
                return redirect(url_for('download_file', filename=output_docx_filename))
            except RuntimeError as e:
                flash(f'Error during conversion: {e}. Make sure Pandoc is installed and in your PATH.')
                # Clean up uploaded file if conversion fails
                if os.path.exists(input_md_path):
                    os.remove(input_md_path)
                return redirect(request.url)
            except Exception as e:
                flash(f'An unexpected error occurred: {e}')
                if os.path.exists(input_md_path):
                    os.remove(input_md_path)
                return redirect(request.url)
        else:
            flash('Invalid file type. Please upload a Markdown (.md) file.')
            return redirect(request.url)
    return render_template('index.html')

@app.route('/outputs/<filename>')
def download_file(filename):
    return send_from_directory(app.config['OUTPUT_FOLDER'], filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
