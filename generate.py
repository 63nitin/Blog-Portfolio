import os
import markdown
import yaml
from jinja2 import Environment, FileSystemLoader
import shutil
import datetime

# ===============================
# Directory Configuration
# ===============================
CONTENT_DIR = "content"
TEMPLATES_DIR = "templates"
OUTPUT_DIR = "output"
ASSETS_DIR = "assets"

# Set up Jinja2 environment
env = Environment(loader=FileSystemLoader(TEMPLATES_DIR))


# ===============================
# Helper Functions
# ===============================
def parse_content(file_path):
    """
    Parses a Markdown file with optional YAML front matter.
    Returns a dictionary of metadata and the rendered HTML content.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        full_content = f.read()

    parts = full_content.split('---', 2)
    data = {}

    if len(parts) > 2:
        # Extract front matter
        front_matter = parts[1]
        body = parts[2]
        data = yaml.safe_load(front_matter) or {}
    else:
        # No front matter
        body = full_content

    # Convert Markdown -> HTML
    data['content'] = markdown.markdown(body)

    return data


def normalize_date(date_value):
    """
    Ensures that date values are always datetime.datetime objects.
    Accepts str (YYYY-MM-DD) or datetime.date objects.
    """
    if isinstance(date_value, str):
        return datetime.datetime.strptime(date_value, '%Y-%m-%d')
    elif isinstance(date_value, datetime.date):
        return datetime.datetime.combine(date_value, datetime.time())
    return None


def copy_assets():
    """
    Copies all files from the assets directory to the output directory.
    """
    target_assets_dir = os.path.join(OUTPUT_DIR, ASSETS_DIR)
    os.makedirs(target_assets_dir, exist_ok=True)

    for file_name in os.listdir(ASSETS_DIR):
        src_path = os.path.join(ASSETS_DIR, file_name)
        dst_path = os.path.join(target_assets_dir, file_name)
        shutil.copyfile(src_path, dst_path)


# ===============================
# Main Build Function
# ===============================
def build_site():
    # Reset output directory
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
        print(f"Removed existing '{OUTPUT_DIR}' directory.")

    os.makedirs(OUTPUT_DIR)
    print(f"Created new '{OUTPUT_DIR}' directory.")

    # Copy assets
    copy_assets()

    # Load templates
    page_template = env.get_template("page.html")
    index_template = env.get_template("index.html")
    blog_index_template = env.get_template("blog-index.html")
    blog_post_template = env.get_template("blog-post.html")

    all_posts = []
    index_data = {}

    # Phase 1: Collect content data
    for root, dirs, files in os.walk(CONTENT_DIR):
        for file_name in files:
            if not file_name.endswith(".md"):
                continue

            input_path = os.path.join(root, file_name)
            data = parse_content(input_path)
            data['file_name'] = file_name

            # Handle blog posts
            if 'blog' in root:
                data['slug'] = file_name.replace('.md', '')

                if 'date' in data:
                    data['date'] = normalize_date(data['date'])

                all_posts.append(data)

            # Handle index page
            if file_name == "index.md":
                index_data = data
            else:
                # Save data into globals if needed (for flexibility)
                globals()[data.get('title', '').replace(' ', '_').lower()] = data

    # Sort blog posts by date (descending)
    all_posts.sort(key=lambda x: x.get('date', datetime.datetime.min), reverse=True)

    # Phase 2: Render pages
    # Render index page
    rendered_index = index_template.render(index_data)
    with open(os.path.join(OUTPUT_DIR, 'index.html'), "w", encoding="utf-8") as f:
        f.write(rendered_index)

    # Render blog index page
    rendered_blog_index = blog_index_template.render(posts=all_posts)
    with open(os.path.join(OUTPUT_DIR, 'blog.html'), "w", encoding="utf-8") as f:
        f.write(rendered_blog_index)

    # Render other static pages (about, services, contact, etc.)
    for file_name in os.listdir(CONTENT_DIR):
        if file_name.endswith(".md") and file_name not in ['index.md', 'blog.md']:
            input_path = os.path.join(CONTENT_DIR, file_name)
            data = parse_content(input_path)
            rendered_html = page_template.render(data)

            output_file_name = file_name.replace(".md", ".html")
            output_path = os.path.join(OUTPUT_DIR, output_file_name)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(rendered_html)

    # Render individual blog posts
    for post in all_posts:
        rendered_post = blog_post_template.render(post)
        output_path = os.path.join(OUTPUT_DIR, 'blog', f"{post['slug']}.html")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(rendered_post)

    print("✅ All pages generated successfully.")


# ===============================
# Entry Point
# ===============================
if __name__ == "__main__":
    build_site()
