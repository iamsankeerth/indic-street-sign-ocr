# GitHub Repository Setup Guide

Follow these steps to create and set up your GitHub repository for the Indic Street Sign OCR project.

## 📋 Prerequisites

Before starting, ensure you have:
- [Git](https://git-scm.com/downloads) installed
- [GitHub account](https://github.com/signup) created
- Project files ready (from this directory)

## 🚀 Step-by-Step Setup

### Step 1: Initialize Git Repository

Open terminal/command prompt in your project directory:

```bash
cd C:\Users\lenovo\Desktop\San\Fun_Projects\indic-transliteration-web
```

Initialize git:

```bash
git init
```

### Step 2: Create .gitignore File

Create a `.gitignore` file:

```bash
# Windows
notepad .gitignore

# Linux/Mac
nano .gitignore
```

Add this content:

```gitignore
# Dependencies
node_modules/
venv/
__pycache__/
*.pyc

# Environment variables
.env
.env.local
.env.*.local

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# OS
.DS_Store
Thumbs.db

# Logs
logs/
*.log
npm-debug.log*

# Test coverage
coverage/
.nyc_output/

# Build outputs
dist/
build/

# Model caches (large files)
*.pth
*.pkl
*.h5
.cache/

# Temporary files
tmp/
temp/
*.tmp

# Benchmark results (optional - include if you want to share)
# benchmark-results/

# Dataset (large files)
*.jpg
*.jpeg
*.png
*.gif
!public/**/*.png
!public/**/*.jpg
!docs/**/*.png
dataset/
images/

# Virtual environment
venv/
env/
ENV/
```

### Step 3: Add Files to Repository

```bash
# Add all files
git add .

# Check status
git status
```

### Step 4: Create Initial Commit

```bash
git commit -m "Initial commit: Indic Street Sign OCR with PP-OCRv5

- Implemented PP-OCRv5 backend with 77x speed improvement
- Created web interface for image upload and transliteration
- Added comprehensive test suite (60 tests)
- Benchmarked against GOT-OCR 2.0 baseline
- Support for Hindi, Tamil, Telugu, English
- GPU acceleration with RTX 2050
- HTTP API with health checks
- Complete documentation and setup guides"
```

### Step 5: Create GitHub Repository

1. Go to [GitHub](https://github.com)
2. Click the "+" icon (top right) → "New repository"
3. Fill in repository details:
   - **Repository name**: `indic-street-sign-ocr`
   - **Description**: "OCR and transliteration for Indic street signs using PP-OCRv5 - 77x faster than traditional models"
   - **Visibility**: Public (recommended) or Private
   - **Initialize**: DO NOT initialize with README (we have one)
   - **Add .gitignore**: None (we created one)
   - **Add license**: None (we'll add MIT)
4. Click "Create repository"

### Step 6: Connect Local to GitHub

Copy the remote URL from GitHub (will be shown after creating repo), then:

```bash
# Add remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/indic-street-sign-ocr.git

# Verify remote
git remote -v

# Push to GitHub
git branch -M main
git push -u origin main
```

### Step 7: Add License File

On GitHub:
1. Go to your repository
2. Click "Add file" → "Create new file"
3. Name: `LICENSE`
4. Click "Choose a license template"
5. Select "MIT License"
6. Click "Review and submit"
7. Click "Commit new file"

Or locally:

```bash
curl -o LICENSE https://raw.githubusercontent.com/licenses/mit-license/master/LICENSE
git add LICENSE
git commit -m "Add MIT license"
git push
```

### Step 8: Create GitHub Topics

On GitHub repository page:
1. Click "Manage topics" (gear icon next to About)
2. Add topics:
   - `ocr`
   - `paddleocr`
   - `indic-languages`
   - `transliteration`
   - `hindi`
   - `tamil`
   - `telugu`
   - `computer-vision`
   - `deep-learning`
   - `street-sign`
3. Click "Save changes"

### Step 9: Enable GitHub Features

1. **Issues**: Enable for bug tracking
   - Settings → General → Issues (check)

2. **Discussions**: Enable for community Q&A
   - Settings → General → Discussions (check)

3. **Wiki**: Optional for extended documentation
   - Settings → General → Wikis (check)

4. **Pages** (optional for demo):
   - Settings → Pages → Source → Select "main" branch
   - Folder: / (root)
   - Click Save

### Step 10: Add Repository Secrets (Optional)

If deploying to cloud platforms:

Settings → Secrets and variables → Actions → New repository secret

Common secrets:
- `DOCKER_USERNAME`
- `DOCKER_PASSWORD`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `HUGGINGFACE_TOKEN` (if using private models)

## 📝 README Template Updates

Before publishing, update these placeholders in README.md:

1. **Badges**: Update username in badge URLs
   ```markdown
   Replace: yourusername
   With: YOUR_ACTUAL_GITHUB_USERNAME
   ```

2. **Clone URL**: Update in Quick Start section
   ```bash
   git clone https://github.com/YOUR_USERNAME/indic-street-sign-ocr.git
   ```

3. **Contact**: Update email and links
   ```markdown
   Email: your.email@example.com
   ```

4. **Demo Screenshot**: Add screenshot
   - Take screenshot of web interface
   - Save as `docs/demo-screenshot.png`
   - Commit and push

## 🔄 Regular Git Workflow

After initial setup, use this workflow:

```bash
# Pull latest changes
git pull origin main

# Create feature branch
git checkout -b feature/new-feature

# Make changes, then commit
git add .
git commit -m "Add new feature: description"

# Push branch
git push origin feature/new-feature

# Create Pull Request on GitHub
# (Then merge and delete branch)

# Update local main
git checkout main
git pull origin main
```

## 🏷️ Release Management

### Create a Release

1. Go to GitHub repository
2. Click "Releases" (right sidebar)
3. Click "Create a new release"
4. Choose a tag (e.g., `v1.0.0`)
5. Add release title: "v1.0.0 - Initial Release"
6. Add description:
   ```markdown
   ## Features
   - PP-OCRv5 backend with 77x speed improvement
   - Web interface for image upload
   - Support for 6 languages
   - Complete test suite
   - GPU acceleration
   
   ## Installation
   See [README.md](README.md) for setup instructions.
   
   ## Benchmarks
   - 77x faster than GOT-OCR 2.0
   - 0.11s inference time
   - 70% less GPU memory
   ```
7. Click "Publish release"

## 🐛 Issue Templates

Create `.github/ISSUE_TEMPLATE/bug_report.md`:

```markdown
---
name: Bug report
about: Create a report to help us improve
title: '[BUG] '
labels: bug
assignees: ''
---

**Describe the bug**
A clear description of the bug.

**To Reproduce**
Steps to reproduce:
1. Go to '...'
2. Click on '...'
3. See error

**Expected behavior**
What should happen.

**Screenshots**
If applicable.

**Environment:**
 - OS: [e.g. Windows 10]
 - Python: [e.g. 3.9]
 - GPU: [e.g. RTX 2050]
 - Browser: [e.g. Chrome 96]

**Additional context**
Any other context.
```

Create `.github/ISSUE_TEMPLATE/feature_request.md`:

```markdown
---
name: Feature request
about: Suggest an idea for this project
title: '[FEATURE] '
labels: enhancement
assignees: ''
---

**Is your feature request related to a problem?**
A clear description of the problem.

**Describe the solution you'd like**
What you want to happen.

**Describe alternatives you've considered**
Any alternative solutions.

**Additional context**
Any other context or screenshots.
```

## 🚀 Quick Reference Commands

```bash
# View status
git status

# View commit history
git log --oneline --graph

# View changes
git diff

# Undo last commit (keep changes)
git reset --soft HEAD~1

# Undo last commit (discard changes)
git reset --hard HEAD~1

# Stash changes temporarily
git stash

# Apply stashed changes
git stash pop

# View branches
git branch -a

# Delete local branch
git branch -d branch-name

# Delete remote branch
git push origin --delete branch-name

# Force push (use with caution)
git push origin main --force

# Fetch all branches
git fetch --all

# Clean untracked files
git clean -fd
```

## 📚 Additional Resources

- [GitHub Docs](https://docs.github.com)
- [Git Cheat Sheet](https://education.github.com/git-cheat-sheet-education.pdf)
- [Semantic Versioning](https://semver.org)
- [Conventional Commits](https://www.conventionalcommits.org)

## ✅ Pre-Launch Checklist

Before sharing your repository:

- [ ] README.md updated with correct URLs
- [ ] .gitignore properly configured
- [ ] LICENSE file added
- [ ] No sensitive data in code
- [ ] No large files in repo (use .gitignore)
- [ ] Demo screenshot added
- [ ] GitHub topics added
- [ ] Issues/Discussions enabled
- [ ] Initial release created
- [ ] Repository set to Public (if desired)

## 🎉 You're Done!

Your repository is now live on GitHub! Share the URL:

```
https://github.com/YOUR_USERNAME/indic-street-sign-ocr
```

Next steps:
1. Share on social media
2. Submit to relevant communities (Reddit, Hacker News, etc.)
3. Write a blog post about your implementation
4. Create video tutorial
5. Engage with users via Issues/Discussions

Good luck! 🚀
