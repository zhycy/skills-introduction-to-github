import os
import unittest
from unittest.mock import patch, MagicMock, mock_open

# Add the directory containing app.py to the Python path
# This might be needed if test_app.py is in a different directory or structure
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.'))) # Assuming app.py is in the same directory

# Import the Flask app and functions to be tested
# It's important that app.py can be imported without starting the server immediately.
# The app.run() call should be inside an `if __name__ == '__main__':` block.
from app import app, allowed_file, extract_text_from_docx, analyze_text_with_deepseek

# Import openai specific errors for mocking
from openai import APIConnectionError, RateLimitError, AuthenticationError, APIError


class AppUtilsTests(unittest.TestCase):
    """Tests for utility functions."""

    def test_allowed_file(self):
        self.assertTrue(allowed_file("test.docx"))
        self.assertFalse(allowed_file("test.doc"))
        self.assertFalse(allowed_file("test.txt"))
        self.assertFalse(allowed_file("testdocx")) # No extension
        self.assertFalse(allowed_file(".docx")) # Only extension

    @patch('app.docx.Document') # Mocking python-docx Document class
    def test_extract_text_from_docx_valid(self, mock_docx_document):
        # Mock the Document object and its paragraphs
        mock_doc_instance = MagicMock()
        mock_para1 = MagicMock()
        mock_para1.text = "Hello world."
        mock_para2 = MagicMock()
        mock_para2.text = "This is a test."
        mock_doc_instance.paragraphs = [mock_para1, mock_para2]
        mock_docx_document.return_value = mock_doc_instance

        text = extract_text_from_docx("fake_path.docx")
        self.assertEqual(text, "Hello world.\nThis is a test.")
        mock_docx_document.assert_called_once_with("fake_path.docx")

    @patch('app.docx.Document', side_effect=Exception("Mocked DOCX load error"))
    def test_extract_text_from_docx_invalid_or_corrupted(self, mock_docx_document):
        text = extract_text_from_docx("corrupted.docx")
        self.assertIsNone(text)
        mock_docx_document.assert_called_once_with("corrupted.docx")

    def test_extract_text_from_docx_file_not_found(self):
        # This will try to open a non-existent file, docx.Document will raise error
        # We expect our function to catch it and return None
        # We can mock open specifically for this, but python-docx handles FileNotFoundError
        # and other IOErrors when trying to open the file path.
        # If python-docx raises an error that is not a plain Exception, this test might need adjustment
        # For now, assuming it raises something that our broad `except Exception` catches.
        with patch('app.docx.Document', side_effect=FileNotFoundError("File not found")):
            text = extract_text_from_docx("non_existent_file.docx")
            self.assertIsNone(text)


class FlaskAppTests(unittest.TestCase):
    """Tests for the Flask application routes and core logic."""

    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False # Disable CSRF for testing forms
        app.config['UPLOAD_FOLDER'] = 'test_uploads' # Use a test upload folder
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        self.client = app.test_client()

    def tearDown(self):
        # Clean up the test upload folder
        if os.path.exists(app.config['UPLOAD_FOLDER']):
            for f in os.listdir(app.config['UPLOAD_FOLDER']):
                os.remove(os.path.join(app.config['UPLOAD_FOLDER'], f))
            os.rmdir(app.config['UPLOAD_FOLDER'])
        pass

    def test_index_get(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Word文档解析器", response.data)

    def test_upload_no_file_selected(self):
        response = self.client.post('/', data={
            'prompt': 'Test prompt'
            # No file part
        }, content_type='multipart/form-data')
        self.assertEqual(response.status_code, 200) # Returns to index
        self.assertIn(b"No file selected", response.data)

    def test_upload_invalid_file_type(self):
        # Create a dummy text file for upload
        from io import BytesIO
        data = {
            'file': (BytesIO(b"this is a test file"), 'test.txt'),
            'prompt': 'Test prompt for invalid file'
        }
        response = self.client.post('/', data=data, content_type='multipart/form-data')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid file type", response.data)

    # To fully test successful upload and processing, we'd need to mock:
    # 1. extract_text_from_docx (to avoid needing a real docx and parsing)
    # 2. analyze_text_with_deepseek (to avoid actual API calls)
    # This makes the test more of a unit test for the route logic rather than full integration.

    @patch('app.extract_text_from_docx')
    @patch('app.analyze_text_with_deepseek')
    def test_upload_successful_flow_mocked(self, mock_analyze, mock_extract):
        # Mock the helper functions
        mock_extract.return_value = "Extracted text from mock."
        mock_analyze.return_value = "Analysis result from mock."

        # Simulate API key being set
        with patch.dict(os.environ, {'DEEPSEEK_API_KEY': 'test_key'}):
            from io import BytesIO
            data = {
                'file': (BytesIO(b"dummy docx content"), 'test.docx'), # Content doesn't matter due to mocking extract_text
                'prompt': 'Test prompt for successful flow'
            }
            response = self.client.post('/', data=data, content_type='multipart/form-data')

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Analysis result from mock.", response.data)
        self.assertIn(b"test.docx", response.data) # Check filename display
        mock_extract.assert_called_once()
        mock_analyze.assert_called_once_with("Extracted text from mock.", 'Test prompt for successful flow')


class DeepSeekInteractionTests(unittest.TestCase):
    """Tests for the DeepSeek API interaction logic."""

    def test_analyze_no_api_key(self):
        # Ensure DEEPSEEK_API_KEY is not set for this test
        with patch.dict(os.environ, {}, clear=True): # Clear os.environ for this context
            result = analyze_text_with_deepseek("some text", "some prompt")
            self.assertIn("API key (DEEPSEEK_API_KEY) is not configured", result)

    @patch('app.openai.OpenAI') # Mock the OpenAI client
    def test_analyze_successful_call(self, mock_openai_client):
        # Configure the mock client and its methods
        mock_chat_instance = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = "Mocked AI response"
        mock_chat_instance.completions.create.return_value = mock_completion
        mock_openai_client.return_value = mock_chat_instance

        with patch.dict(os.environ, {'DEEPSEEK_API_KEY': 'fake_key'}):
            result = analyze_text_with_deepseek("Test content", "Test prompt")

        self.assertEqual(result, "Mocked AI response")
        mock_openai_client.assert_called_once_with(
            api_key='fake_key',
            base_url="https://api.deepseek.com/v1"
        )
        mock_chat_instance.completions.create.assert_called_once()
        args, kwargs = mock_chat_instance.completions.create.call_args
        self.assertEqual(kwargs['model'], "deepseek-chat")
        self.assertIn("Test content", kwargs['messages'][1]['content'])
        self.assertIn("Test prompt", kwargs['messages'][1]['content'])

    @patch('app.openai.OpenAI')
    def test_analyze_api_connection_error(self, mock_openai_client):
        mock_chat_instance = MagicMock()
        mock_chat_instance.completions.create.side_effect = APIConnectionError(request=MagicMock()) # request arg is mandatory for this error
        mock_openai_client.return_value = mock_chat_instance

        with patch.dict(os.environ, {'DEEPSEEK_API_KEY': 'fake_key'}):
            result = analyze_text_with_deepseek("text", "prompt")
        self.assertIn("Could not connect to DeepSeek API", result)

    @patch('app.openai.OpenAI')
    def test_analyze_authentication_error(self, mock_openai_client):
        mock_chat_instance = MagicMock()
        # For AuthenticationError, response and body are needed by the constructor
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_chat_instance.completions.create.side_effect = AuthenticationError(message="Auth error", response=mock_response, body=None)
        mock_openai_client.return_value = mock_chat_instance

        with patch.dict(os.environ, {'DEEPSEEK_API_KEY': 'fake_key_auth_error'}):
            result = analyze_text_with_deepseek("text", "prompt")
        self.assertIn("DeepSeek API authentication failed", result)


if __name__ == '__main__':
    unittest.main(verbosity=2)

# To run these tests:
# 1. Ensure DEEPSEEK_API_KEY is either unset or set to a dummy value for most tests.
#    Some tests specifically manipulate it using patch.dict.
# 2. Navigate to the directory containing app.py and test_app.py.
# 3. Run `python -m unittest test_app.py` or `python test_app.py`.
#
# Note: If app.py uses `app.run(debug=True)` at the global level,
# importing it might start the server. Ensure `app.run()` is guarded
# by `if __name__ == '__main__':`. This is already the case in the provided app.py.
#
# The `sys.path.insert` line is a common way to handle imports in test files
# when the project structure isn't a full package.
# For a more complex project, a proper package structure and `setup.py` or `pyproject.toml`
# would manage paths better.
