import re
from docx import Document
from docx.document import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph

# --- Configuration for Regular Expressions ---
# Chinese characters for numbers, "Chapter", "Section", "Article"
# Adjust these if your documents use different numbering or terms (e.g., "Part", "Clause")
PATTERNS = {
    "chapter": re.compile(r"^\s*第\s*[一二三四五六七八九十百千万零〇\d]+\s*章\s*(.*)", re.IGNORECASE),
    "section": re.compile(r"^\s*第\s*[一二三四五六七八九十百千万零〇\d]+\s*节\s*(.*)", re.IGNORECASE),
    "article": re.compile(r"^\s*第\s*[一二三四五六七八九十百千万零〇\d]+\s*条\s*(.*)", re.IGNORECASE),
    # Fallback for section-like structures that might not use "节" but are common in legal/technical docs
    "subsection": re.compile(r"^\s*([一二三四五六七八九十百千万零〇\d]+|[（(][一二三四五六七八九十百千万零〇\d]+[）)])\s*[、．.]?\s*(?!第)([^第\n]+)", re.IGNORECASE),
}

# --- Helper Functions ---
def create_node(title, content="", children=None):
    """Creates a new node for the parsed structure."""
    return {"title": title.strip(), "content": content.strip(), "children": children or []}

def get_paragraph_text(p):
    """Extracts text from a paragraph, handling potential non-text elements if necessary."""
    return p.text.strip()

def detect_document_structure_type(paragraphs_text):
    """
    Analyzes paragraph texts to determine the primary structure type.
    Returns "chapter", "article", or "paragraph".
    """
    has_chapter = False
    has_section = False
    has_article = False

    for text in paragraphs_text:
        if PATTERNS["chapter"].match(text):
            has_chapter = True
        if PATTERNS["section"].match(text):
            has_section = True
        if PATTERNS["article"].match(text):
            has_article = True
            # If articles are found, they usually take precedence over plain paragraph or subsection detection
            # unless chapters/sections are also present.

    if has_chapter or has_section: # If there are chapters or sections, it's chapter-based.
        return "chapter"
    if has_article: # If no chapters/sections but articles, it's article-based.
        return "article"
    return "paragraph" # Default to paragraph-based.


# --- Core Parsing Logic ---
def parse_by_structure(document_elements, structure_type):
    """
    Parses the document based on the detected structure type.
    `document_elements` is a list of Paragraph and Table objects.
    """
    root_node = create_node("Document Root")

    if not document_elements:
        root_node["content"] = "Document is empty or contains no processable content."
        return root_node

    if structure_type == "chapter":
        parse_chapters_and_sections(document_elements, root_node["children"])
    elif structure_type == "article":
        parse_articles(document_elements, root_node["children"])
    elif structure_type == "paragraph":
        parse_paragraphs_default(document_elements, root_node["children"])

    # Consolidate root content if only one top-level child and root has no direct content
    if len(root_node["children"]) == 1 and not root_node["content"]:
        return root_node["children"][0] # Promote the single child to be the root
    elif not root_node["children"] and not root_node["content"]: # Handle empty after parsing
        root_node["content"] = "No structured content found according to detected type."

    return root_node


def iter_block_items(parent):
    """
    Yield Paragraph and Table objects in document order.
    Taken from python-docx documentation.
    """
    if isinstance(parent, DocxDocument):
        parent_elm = parent.element.body
    elif isinstance(parent, Table._Cell): # Corrected class for cell if needed
        parent_elm = parent._tc
    else:
        raise ValueError("Parent must be Document or _Cell")

    for child in parent_elm.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)


def parse_chapters_and_sections(document_elements, parent_list):
    """
    Parses elements into a chapter/section structure.
    Maximum unit is '节'.
    """
    current_chapter = None
    current_section = None

    for element in document_elements:
        if isinstance(element, Paragraph):
            text = get_paragraph_text(element)
            if not text: continue

            match_chapter = PATTERNS["chapter"].match(text)
            match_section = PATTERNS["section"].match(text)

            if match_chapter:
                title = match_chapter.group(0).strip() # Full title including "Chapter X"
                current_chapter = create_node(title)
                parent_list.append(current_chapter)
                current_section = None # Reset section when a new chapter starts
            elif match_section:
                title = match_section.group(0).strip() # Full title including "Section X"
                # If a section appears without a chapter, create a default chapter or add to root
                if not current_chapter:
                    # Option 1: Create a default chapter for orphaned sections
                    # current_chapter = create_node("Default Chapter (Implicit)")
                    # parent_list.append(current_chapter)
                    # Option 2: Add section directly to the parent_list (root or previous chapter's children)
                    # This makes more sense if sections can be top-level.
                    # For now, let's assume sections are under chapters.
                    # If you want sections to be possible top-level items, this logic needs adjustment.
                    if not parent_list or parent_list[-1]["title"].startswith("第") and "章" not in parent_list[-1]["title"]:
                        # If the list is empty or the last item is not a chapter, create an implicit chapter
                        current_chapter = create_node("Implicit Chapter")
                        parent_list.append(current_chapter)

                current_section = create_node(title)
                (current_chapter["children"] if current_chapter else parent_list).append(current_section)
            else:
                # Content belongs to the current section, or chapter if no section, or root if neither
                target_node = current_section if current_section else current_chapter
                if target_node:
                    target_node["content"] += (("\n" if target_node["content"] else "") + text)
                else:
                    # Orphan paragraph, add as a plain text node to the parent list
                    # This might happen if text appears before any chapter/section
                    # Or, if you want to collect all non-chapter/section text at the root level
                    # For now, let's create a default node for such content
                    if not parent_list or not parent_list[-1]["title"].startswith("Paragraph"):
                         # Create a new paragraph node if the last one isn't a generic paragraph
                        para_node = create_node(f"Paragraph {len(parent_list) + 1}", text)
                        parent_list.append(para_node)
                    else: # Append to existing generic paragraph node
                        parent_list[-1]["content"] += "\n" + text


        elif isinstance(element, Table):
            # For now, convert table to a simple text representation or skip
            # A more sophisticated table parsing can be added later
            table_text = "\n--- Table Start ---\n"
            for row in element.rows:
                row_texts = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                table_text += "| " + " | ".join(row_texts) + " |\n"
            table_text += "--- Table End ---\n"

            target_node = current_section if current_section else current_chapter
            if target_node:
                target_node["content"] += ("\n" + table_text)
            else: # Table not under any chapter/section
                parent_list.append(create_node(f"Table {len(parent_list)+1}", table_text))


def parse_articles(document_elements, parent_list):
    """Parses elements into an article-based structure."""
    current_article = None
    for element in document_elements:
        if isinstance(element, Paragraph):
            text = get_paragraph_text(element)
            if not text: continue

            match_article = PATTERNS["article"].match(text)
            if match_article:
                title = match_article.group(0).strip() # Full title "Article X"
                # If there's a specific title part after "条", use it. Otherwise, use the full match.
                # title_suffix = match_article.group(1).strip()
                # title = f"第{match_article.group(0).split('条')[0].strip().split('第')[-1]}条 {title_suffix}" if title_suffix else match_article.group(0).strip()

                current_article = create_node(title)
                parent_list.append(current_article)
            else:
                if current_article:
                    current_article["content"] += (("\n" if current_article["content"] else "") + text)
                else: # Text before any article
                    if not parent_list or not parent_list[-1]["title"].startswith("Paragraph"):
                        para_node = create_node(f"Paragraph {len(parent_list) + 1}", text)
                        parent_list.append(para_node)
                    else:
                        parent_list[-1]["content"] += "\n" + text

        elif isinstance(element, Table):
            table_text = "\n--- Table Start ---\n"
            for row in element.rows:
                row_texts = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                table_text += "| " + " | ".join(row_texts) + " |\n"
            table_text += "--- Table End ---\n"
            if current_article:
                current_article["content"] += ("\n" + table_text)
            else: # Table not under any article
                 parent_list.append(create_node(f"Table {len(parent_list)+1}", table_text))


def parse_paragraphs_default(document_elements, parent_list):
    """Parses elements as a flat list of paragraphs and tables."""
    para_count = 1
    table_count = 1
    for element in document_elements:
        if isinstance(element, Paragraph):
            text = get_paragraph_text(element)
            if text:
                parent_list.append(create_node(f"Paragraph {para_count}", text))
                para_count += 1
        elif isinstance(element, Table):
            table_text = "\n--- Table Start ---\n"
            for row in element.rows:
                row_texts = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                table_text += "| " + " | ".join(row_texts) + " |\n"
            table_text += "--- Table End ---\n"
            parent_list.append(create_node(f"Table {table_count}", table_text))
            table_count +=1

# --- Main Public Function ---
def parse_document(filepath):
    """
    Parses a Word document (.docx) and extracts its structure into a tree.
    The structure can be chapter/section-based, article-based, or paragraph-based.
    """
    try:
        document = Document(filepath)
        if not document.paragraphs and not document.tables: # Check if document is truly empty
             return create_node("Document Empty", "The document contains no paragraphs or tables.")

        # Get all top-level block items (paragraphs and tables)
        all_elements = list(iter_block_items(document))

        # Extract text from paragraphs for structure detection
        # We only use paragraph text for detection, tables are handled during parsing.
        paragraph_texts = [get_paragraph_text(p) for p in all_elements if isinstance(p, Paragraph) and get_paragraph_text(p)]

        if not paragraph_texts and not any(isinstance(el, Table) for el in all_elements):
            return create_node("Document Empty", "The document contains no textual content or tables.")

        structure_type = detect_document_structure_type(paragraph_texts)

        # print(f"Detected structure type: {structure_type}") # For debugging

        parsed_structure = parse_by_structure(all_elements, structure_type)

        # Final check for completely empty result after parsing (e.g. only empty paragraphs)
        if not parsed_structure["children"] and not parsed_structure["content"] and parsed_structure["title"] == "Document Root":
             parsed_structure["content"] = "No parsable content found based on detected structure."

        return parsed_structure

    except Exception as e:
        # Log the full error traceback for debugging on the server
        import traceback
        print(f"Error parsing document: {filepath}")
        print(traceback.format_exc())
        return create_node("Error Parsing Document", f"An unexpected error occurred: {str(e)}")


if __name__ == '__main__':
    # --- Test Cases ---
    # You would create actual .docx files for these tests.
    # For demonstration, I'll describe what they should contain.

    # Test 1: Chapter/Section Document
    # Content:
    #   第 一 章 Introduction
    #   This is intro content.
    #   第 一 节 Background
    #   Background details.
    #   第 二 节 Objective
    #   Objective details.
    #   第 二 章 Methodology
    #   Methodology content.
    #   第 一 节 Approach
    #   Approach details.

    # Test 2: Article Document
    # Content:
    #   Preamble text.
    #   第 一 条 Definition
    #   Definition of terms.
    #   第 二 条 Application
    #   Application scope.
    #   Some more text for article two.

    # Test 3: Paragraph Document
    # Content:
    #   This is the first paragraph.
    #   This is the second paragraph, with some more text.
    #   A third paragraph.

    # Test 4: Mixed or Tricky Document (e.g., sections without chapters)
    # Content:
    #   第 一 节 Orphan Section
    #   Content of orphan section.
    #   Some plain paragraph.

    # Test 5: Document with tables
    # Content:
    #   第 一 章 With Table
    #   Here is a table:
    #   [Table: Col1 | Col2 ]
    #   [      Val1 | Val2 ]
    #   Text after table.

    print("--- Parser Test Runner ---")
    # To run tests:
    # 1. Create dummy .docx files (e.g., dummy_chapter.docx, dummy_article.docx, etc.)
    #    based on the descriptions above.
    # 2. Uncomment the parse_document calls below and check the output.

    # Example of creating a dummy docx for testing (requires python-docx)
    from docx import Document as DocCreator
    import os

    if not os.path.exists("test_docs"):
        os.makedirs("test_docs")

    # Create Chapter/Section Doc
    doc_chapter = DocCreator()
    doc_chapter.add_paragraph("第 一 章 Introduction")
    doc_chapter.add_paragraph("This is intro content.")
    doc_chapter.add_paragraph("第 一 节 Background")
    doc_chapter.add_paragraph("Background details.")
    doc_chapter.add_paragraph("第 二 节 Objective")
    doc_chapter.add_paragraph("Objective details.")
    doc_chapter.add_paragraph("第 二 章 Methodology")
    doc_chapter.add_paragraph("Methodology content.")
    doc_chapter.add_paragraph("第 一 节 Approach")
    doc_chapter.add_paragraph("Approach details.")
    doc_chapter.save("test_docs/dummy_chapter.docx")

    # Create Article Doc
    doc_article = DocCreator()
    doc_article.add_paragraph("Preamble text before any articles.")
    doc_article.add_paragraph("第 一 条 Definition of Terms")
    doc_article.add_paragraph("This is the definition of term A.")
    doc_article.add_paragraph("This is the definition of term B.")
    doc_article.add_paragraph("第 二 条 Scope and Application")
    doc_article.add_paragraph("This article applies to all widgets.")
    doc_article.add_paragraph("Further details on scope.")
    doc_article.save("test_docs/dummy_article.docx")

    # Create Paragraph Doc
    doc_para = DocCreator()
    doc_para.add_paragraph("This is the first paragraph of a simple document.")
    doc_para.add_paragraph("The second paragraph contains more text to see how it's handled.")
    doc_para.add_paragraph("A third paragraph follows.")
    doc_para.add_paragraph("") # Empty paragraph
    doc_para.add_paragraph("Fourth paragraph after an empty one.")
    doc_para.save("test_docs/dummy_paragraph.docx")

    # Create Doc with Table
    doc_table = DocCreator()
    doc_table.add_paragraph("第 一 章 Data")
    doc_table.add_paragraph("Here is some data in a table:")
    table_data = [
        ["ID", "Name", "Value"],
        ["1", "Alpha", "100"],
        ["2", "Beta", "200"],
    ]
    table = doc_table.add_table(rows=1, cols=3)
    hdr_cells = table.rows[0].cells
    hdr_cells[0].text = table_data[0][0]
    hdr_cells[1].text = table_data[0][1]
    hdr_cells[2].text = table_data[0][2]
    for item in table_data[1:]:
        row_cells = table.add_row().cells
        row_cells[0].text = item[0]
        row_cells[1].text = item[1]
        row_cells[2].text = item[2]
    doc_table.add_paragraph("Text following the table.")
    doc_table.save("test_docs/dummy_table.docx")

    # Create Empty Doc
    doc_empty = DocCreator()
    doc_empty.save("test_docs/dummy_empty.docx")


    test_files = {
        "Chapter/Section": "test_docs/dummy_chapter.docx",
        "Article": "test_docs/dummy_article.docx",
        "Paragraph": "test_docs/dummy_paragraph.docx",
        "With Table": "test_docs/dummy_table.docx",
        "Empty": "test_docs/dummy_empty.docx"
    }

    import json
    for name, path in test_files.items():
        print(f"\n--- Testing: {name} ({path}) ---")
        if os.path.exists(path):
            parsed_structure = parse_document(path)
            print(json.dumps(parsed_structure, indent=2, ensure_ascii=False))
        else:
            print(f"Test file not found: {path}")

    # Test with a non-existent file
    print(f"\n--- Testing: Non-existent file ---")
    parsed_structure_non_existent = parse_document("non_existent_file.docx")
    print(json.dumps(parsed_structure_non_existent, indent=2, ensure_ascii=False))
