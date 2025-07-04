<header>

<!--
  <<< Author notes: Course header >>>
  Include a 1280×640 image, course title in sentence case, and a concise description in emphasis.
  In your repository settings: enable template repository, add your 1280×640 social image, auto delete head branches.
  Add your open source license, GitHub uses MIT license.
-->

# Introduction to GitHub

_Get started using GitHub in less than an hour._

</header>

<!--
  <<< Author notes: Step 1 >>>
  Choose 3-5 steps for your course.
  The first step is always the hardest, so pick something easy!
  Link to docs.github.com for further explanations.
  Encourage users to open new tabs for steps!
-->

## Step 1: Create a branch

_Welcome to "Introduction to GitHub"! :wave:_

**What is GitHub?**: GitHub is a collaboration platform that uses _[Git](https://docs.github.com/get-started/quickstart/github-glossary#git)_ for versioning. GitHub is a popular place to share and contribute to [open-source](https://docs.github.com/get-started/quickstart/github-glossary#open-source) software.
<br>:tv: [Video: What is GitHub?](https://www.youtube.com/watch?v=pBy1zgt0XPc)

**What is a repository?**: A _[repository](https://docs.github.com/get-started/quickstart/github-glossary#repository)_ is a project containing files and folders. A repository tracks versions of files and folders. For more information, see "[About repositories](https://docs.github.com/en/repositories/creating-and-managing-repositories/about-repositories)" from GitHub Docs.

**What is a branch?**: A _[branch](https://docs.github.com/en/get-started/quickstart/github-glossary#branch)_ is a parallel version of your repository. By default, your repository has one branch named `main` and it is considered to be the definitive branch. Creating additional branches allows you to copy the `main` branch of your repository and safely make any changes without disrupting the main project. Many people use branches to work on specific features without affecting any other parts of the project.

Branches allow you to separate your work from the `main` branch. In other words, everyone's work is safe while you contribute. For more information, see "[About branches](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-branches)".

**What is a profile README?**: A _[profile README](https://docs.github.com/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/managing-your-profile-readme)_ is essentially an "About me" section on your GitHub profile where you can share information about yourself with the community on GitHub.com. GitHub shows your profile README at the top of your profile page. For more information, see "[Managing your profile README](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/managing-your-profile-readme)".

![profile-readme-example](/images/profile-readme-example.png)

### :keyboard: Activity: Your first branch

1. Open a new browser tab and navigate to your newly made repository. Then, work on the steps in your second tab while you read the instructions in this tab.
2. Navigate to the **< > Code** tab in the header menu of your repository.

   ![code-tab](/images/code-tab.png)

3. Click on the **main** branch drop-down.

   ![main-branch-dropdown](/images/main-branch-dropdown.png)

4. In the field, name your branch `my-first-branch`. In this case, the name must be `my-first-branch` to trigger the course workflow.
5. Click **Create branch: my-first-branch** to create your branch.

   ![create-branch-button](/images/create-branch-button.png)

   The branch will automatically switch to the one you have just created.
   The **main** branch drop-down bar will reflect your new branch and display the new branch name.

6. Wait about 20 seconds then refresh this page (the one you're following instructions from). [GitHub Actions](https://docs.github.com/en/actions) will automatically update to the next step.

<footer>

<!--
  <<< Author notes: Footer >>>
  Add a link to get support, GitHub status page, code of conduct, license link.
-->

---

Get help: [Post in our discussion board](https://github.com/orgs/skills/discussions/categories/introduction-to-github) &bull; [Review the GitHub status page](https://www.githubstatus.com/)

&copy; 2024 GitHub &bull; [Code of Conduct](https://www.contributor-covenant.org/version/2/1/code_of_conduct/code_of_conduct.md) &bull; [MIT License](https://gh.io/mit)

</footer>

---

## Markdown to Word Converter Web Application

This is a simple Flask web application that allows you to upload a Markdown file (`.md`) and convert it into a Microsoft Word document (`.docx`), preserving formatting, including tables.

### Features

-   Upload Markdown files.
-   Convert Markdown to DOCX using Pandoc.
-   Download the converted Word document.
-   Basic error handling.

### Prerequisites

-   Python 3.7+
-   Pandoc: This application relies on Pandoc for the conversion. You need to have Pandoc installed and accessible in your system's PATH.
    -   You can download Pandoc from [pandoc.org/installing.html](https://pandoc.org/installing.html).
    -   On macOS with Homebrew: `brew install pandoc`
    -   On Debian/Ubuntu: `sudo apt-get install pandoc`
    -   On Windows: Use the installer from the Pandoc website.

### Setup and Running the Application

1.  **Clone the repository (or download the files):**
    ```bash
    git clone <repository-url>
    cd <repository-directory>
    ```

2.  **Create a virtual environment (recommended):**
    ```bash
    python -m venv venv
    ```
    Activate the virtual environment:
    -   On Windows:
        ```bash
        .\venv\Scripts\activate
        ```
    -   On macOS/Linux:
        ```bash
        source venv/bin/activate
        ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the Flask application:**
    ```bash
    python app.py
    ```
    The application will start, and you can access it by navigating to `http://127.0.0.1:5000` in your web browser.

5.  **Using the application:**
    -   Open your browser to `http://127.0.0.1:5000`.
    -   Click "Choose File" and select your Markdown (`.md`) file.
    -   Click "Convert and Download".
    -   Your browser will download the converted `.docx` file.
    -   If there's an error (e.g., Pandoc not found, invalid file type), a message will be displayed.

### File Structure

```
.
├── app.py                # Main Flask application
├── requirements.txt      # Python dependencies
├── templates/
│   └── index.html        # HTML template for the upload page
├── uploads/              # Temporary storage for uploaded MD files (auto-created, gitignored)
├── outputs/              # Temporary storage for converted DOCX files (auto-created, gitignored)
├── .gitignore            # Specifies intentionally untracked files that Git should ignore
└── README.md             # This file
```

### How it Works

The application uses the `pypandoc` library, which is a Python wrapper for Pandoc. When a Markdown file is uploaded:
1. It's saved to the `uploads` directory with a unique name.
2. `pypandoc.convert_file()` is called to instruct Pandoc to perform the conversion from Markdown to DOCX.
3. The resulting `.docx` file is saved to the `outputs` directory.
4. The user is then redirected to a URL that serves the converted file for download.
5. Uploaded and generated files are stored temporarily and are not meant for permanent storage.

The `extra_args=['--standalone']` option is used with `pypandoc` to ensure the DOCX file is self-contained.

### Troubleshooting

-   **Pandoc not found error**: Ensure Pandoc is correctly installed and its installation directory is added to your system's PATH environment variable. You can check by typing `pandoc --version` in your terminal.
-   **File format issues**: While Pandoc is excellent, complex Markdown structures or highly specific styling might not always translate perfectly to DOCX. For best results, use standard Markdown syntax. Tables are generally well-supported.
