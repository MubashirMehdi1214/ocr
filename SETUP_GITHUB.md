# GitHub Setup Guide

Step-by-step guide to push this project to GitHub.

## Prerequisites

- Git installed on your system
- GitHub account created
- SSH key configured (recommended) or HTTPS credentials ready

## Step 1: Initialize Git Repository

Open terminal/command prompt in the project directory and run:

```bash
cd c:\Users\hp\Desktop\Project_OCR

# Initialize git repository
git init

# Check status
git status
```

## Step 2: Create .gitignore (Already Done)

The `.gitignore` file is already configured to exclude:
- Python cache files
- Virtual environments
- Data and model files
- Logs
- Environment files (.env)
- IDE files

## Step 3: Stage All Files

```bash
# Add all files to staging
git add .

# Check what will be committed
git status
```

## Step 4: Create Initial Commit

```bash
# Create initial commit
git commit -m "Initial commit: Enterprise OCR Pipeline v1.0.0

- Multi-model OCR support (PaddleOCR, DeepSeekOCR, DocTR, EasyOCR)
- Document classification and structured extraction
- Multi-page invoice merging
- FastAPI REST API
- Docker deployment
- Comprehensive documentation
- Cost optimized (<$8 per 10k pages)
- Scalable to 30,000+ pages/month"
```

## Step 5: Create GitHub Repository

### Option A: Via GitHub Website

1. Go to https://github.com
2. Click the "+" icon in the top right
3. Select "New repository"
4. Fill in details:
   - **Repository name**: `OCR-Pipeline` or `Enterprise-OCR-Pipeline`
   - **Description**: "Production-ready OCR pipeline with multi-model support, document classification, and structured JSON extraction. Processes 30,000+ pages/month at <$8 per 10k pages."
   - **Visibility**: Choose Public or Private
   - **DO NOT** initialize with README (we already have one)
5. Click "Create repository"

### Option B: Via GitHub CLI (if installed)

```bash
gh repo create OCR-Pipeline --public --source=. --remote=origin --push
```

## Step 6: Connect Local Repository to GitHub

After creating the repository on GitHub, you'll see instructions. Use one of these methods:

### Method A: HTTPS (Simpler)

```bash
# Add remote repository
git remote add origin https://github.com/YOUR_USERNAME/OCR-Pipeline.git

# Verify remote
git remote -v

# Push to GitHub
git branch -M main
git push -u origin main
```

### Method B: SSH (More Secure)

```bash
# Add remote repository
git remote add origin git@github.com:YOUR_USERNAME/OCR-Pipeline.git

# Verify remote
git remote -v

# Push to GitHub
git branch -M main
git push -u origin main
```

**Replace `YOUR_USERNAME` with your actual GitHub username!**

## Step 7: Verify Upload

1. Go to your repository on GitHub
2. Verify all files are uploaded
3. Check that README.md is displayed properly

## Step 8: Configure Repository Settings (Optional)

### Add Topics/Tags

Go to repository → About (gear icon) → Add topics:
- `ocr`
- `document-processing`
- `machine-learning`
- `computer-vision`
- `paddleocr`
- `fastapi`
- `docker`
- `python`
- `invoice-processing`
- `document-classification`

### Enable GitHub Pages (Optional)

If you want to host documentation:
1. Go to Settings → Pages
2. Select source: main branch, /docs folder
3. Save

### Add Repository Description

Click the gear icon next to "About" and add:
```
Production-ready OCR pipeline with multi-model support, intelligent classification, and structured JSON extraction. Scalable, cost-optimized (<$8/10k pages), and deployment-ready.
```

### Add Website (Optional)

If you deploy the API, add the URL here.

## Step 9: Create Release (Optional)

```bash
# Create and push a tag
git tag -a v1.0.0 -m "Release v1.0.0: Initial production release"
git push origin v1.0.0
```

Then on GitHub:
1. Go to Releases
2. Click "Create a new release"
3. Select tag v1.0.0
4. Title: "v1.0.0 - Initial Release"
5. Description: Copy from CHANGELOG.md
6. Publish release

## Step 10: Add Badges to README (Optional)

Add these to the top of README.md:

```markdown
![Python Version](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Docker](https://img.shields.io/badge/docker-ready-blue.svg)
![Status](https://img.shields.io/badge/status-production-success.svg)
```

Then commit and push:
```bash
git add README.md
git commit -m "Add badges to README"
git push
```

## Common Issues and Solutions

### Issue: "Permission denied (publickey)"

**Solution**: Set up SSH key or use HTTPS instead

```bash
# Remove SSH remote
git remote remove origin

# Add HTTPS remote
git remote add origin https://github.com/YOUR_USERNAME/OCR-Pipeline.git
```

### Issue: "Repository not found"

**Solution**: Check repository name and username

```bash
# Check current remote
git remote -v

# Update remote URL
git remote set-url origin https://github.com/CORRECT_USERNAME/CORRECT_REPO_NAME.git
```

### Issue: "Failed to push some refs"

**Solution**: Pull first if repository has changes

```bash
git pull origin main --rebase
git push origin main
```

### Issue: Large files rejected

**Solution**: Files over 100MB need Git LFS

```bash
# Install Git LFS
git lfs install

# Track large files
git lfs track "*.pth"
git lfs track "*.onnx"

# Add and commit
git add .gitattributes
git commit -m "Add Git LFS tracking"
git push
```

## Maintaining the Repository

### Regular Updates

```bash
# Make changes to files
# ...

# Stage changes
git add .

# Commit with descriptive message
git commit -m "Update: description of changes"

# Push to GitHub
git push
```

### Creating Branches

```bash
# Create and switch to new branch
git checkout -b feature/new-feature

# Make changes and commit
git add .
git commit -m "Add: new feature"

# Push branch to GitHub
git push -u origin feature/new-feature
```

### Merging Changes

```bash
# Switch to main branch
git checkout main

# Merge feature branch
git merge feature/new-feature

# Push to GitHub
git push
```

## Collaboration

### Enable Issues

Go to Settings → Features → Check "Issues"

### Enable Discussions (Optional)

Go to Settings → Features → Check "Discussions"

### Add Collaborators

Go to Settings → Collaborators → Add people

### Set Branch Protection (Recommended)

Go to Settings → Branches → Add rule:
- Branch name pattern: `main`
- Check "Require pull request reviews before merging"
- Check "Require status checks to pass before merging"

## Quick Reference Commands

```bash
# Check status
git status

# Add files
git add .

# Commit
git commit -m "message"

# Push
git push

# Pull
git pull

# View remotes
git remote -v

# View branches
git branch -a

# Create branch
git checkout -b branch-name

# Switch branch
git checkout branch-name

# View log
git log --oneline

# View changes
git diff
```

## Next Steps

1. ✅ Push code to GitHub
2. Add README badges
3. Create first release (v1.0.0)
4. Set up GitHub Actions for CI/CD (optional)
5. Enable GitHub Pages for documentation (optional)
6. Add issue templates
7. Add pull request template
8. Set up branch protection
9. Invite collaborators
10. Share repository link

## Support

If you encounter issues:
1. Check GitHub's documentation: https://docs.github.com
2. Search Stack Overflow
3. Check Git documentation: https://git-scm.com/doc

---

**Your repository is now ready to be shared with the world!** 🚀
