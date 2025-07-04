document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('upload-form');
    const fileInput = document.getElementById('file-upload');
    const treeContainer = document.getElementById('tree-container');
    const loadingDiv = document.getElementById('loading');
    const errorMessageDiv = document.getElementById('error-message');
    const fileUploadLabel = document.querySelector('.custom-file-upload');
    const submitButton = form.querySelector('button[type="submit"]');

    fileInput.addEventListener('change', function() {
        if (fileInput.files.length > 0) {
            fileUploadLabel.textContent = fileInput.files[0].name;
        } else {
            fileUploadLabel.textContent = 'Choose Word File (.docx)';
        }
    });

    form.addEventListener('submit', async function(event) {
        event.preventDefault();
        errorMessageDiv.style.display = 'none';
        errorMessageDiv.textContent = '';
        treeContainer.innerHTML = ''; // Clear previous results

        if (!fileInput.files || fileInput.files.length === 0) {
            showError('Please select a file to upload.');
            return;
        }

        const formData = new FormData();
        formData.append('file', fileInput.files[0]);

        loadingDiv.style.display = 'block';
        submitButton.disabled = true;
        fileUploadLabel.style.cursor = 'not-allowed';


        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData,
            });

            const result = await response.json(); // Parse JSON regardless of response.ok

            if (response.ok) {
                if (result.data) {
                    renderTree(result.data, treeContainer);
                } else {
                    showError(result.message || 'No data returned from server.');
                }
            } else {
                let errorMsg = result.error || `Server error: ${response.status}`;
                if (result.details) {
                    errorMsg += ` (Details: ${result.details})`;
                }
                showError(errorMsg);
            }
        } catch (error) {
            showError(`A network or unexpected error occurred: ${error.message}`);
            console.error('Upload error:', error);
        } finally {
            loadingDiv.style.display = 'none';
            submitButton.disabled = false;
            fileUploadLabel.style.cursor = 'pointer';
        }
    });

    function showError(message) {
        errorMessageDiv.textContent = message;
        errorMessageDiv.style.display = 'block';
    }

    function renderTree(nodeData, parentElement) {
        if (!nodeData) return;

        const ul = document.createElement('ul');
        ul.classList.add('tree');

        const rootLi = createNodeElement(nodeData, true); // Assume the first node is the root
        ul.appendChild(rootLi);

        parentElement.appendChild(ul);
    }

    function createNodeElement(nodeData, isRoot = false) {
        const li = document.createElement('li');
        const nodeDiv = document.createElement('div');
        nodeDiv.classList.add('tree-node');

        const toggle = document.createElement('span');
        toggle.classList.add('toggle');

        const titleSpan = document.createElement('span');
        titleSpan.classList.add('title');
        titleSpan.textContent = nodeData.title || 'Untitled';

        nodeDiv.appendChild(toggle);
        nodeDiv.appendChild(titleSpan);

        const contentDiv = document.createElement('div');
        contentDiv.classList.add('content');
        contentDiv.textContent = nodeData.content || '';
        // contentDiv.style.display = 'none'; // Content hidden by default

        li.appendChild(nodeDiv);
        li.appendChild(contentDiv);

        let childrenUl = null;
        if (nodeData.children && nodeData.children.length > 0) {
            toggle.textContent = '►'; // Collapsed state
            childrenUl = document.createElement('ul');
            childrenUl.style.display = 'none'; // Children hidden by default
            nodeData.children.forEach(childNode => {
                childrenUl.appendChild(createNodeElement(childNode));
            });
            li.appendChild(childrenUl);
        } else {
            toggle.textContent = '▪'; // Leaf node
        }

        nodeDiv.addEventListener('click', function(e) {
            // Prevent click on content from toggling
            if (e.target !== nodeDiv && e.target !== titleSpan && e.target !== toggle) {
                return;
            }

            const isExpanded = nodeDiv.classList.toggle('expanded');
            contentDiv.style.display = isExpanded ? 'block' : 'none';

            if (childrenUl) {
                childrenUl.style.display = isExpanded ? 'block' : 'none';
                toggle.textContent = isExpanded ? '▼' : '►';
            }
        });

        // If it's the root, expand its content by default
        if (isRoot) {
            nodeDiv.classList.add('expanded');
            contentDiv.style.display = 'block';
            if (childrenUl) {
                childrenUl.style.display = 'block';
                 toggle.textContent = '▼';
            }
        }


        return li;
    }
});
