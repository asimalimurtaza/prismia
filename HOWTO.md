
# Project Setup & Contribution Guide

This document explains how to get the project running again and outlines the workflow to safely continue development. Please read it carefully before making any changes.


## 1. Getting the Updated Repository

1. **Pull the latest changes from `origin/main`:**

   ```bash
   git pull origin main
   ```

2. **If major conflicts occur**

   * Make a backup of your current work (copy your working directory somewhere safe).
   * Optionally **re-clone the repository** to ensure a clean, updated codebase:

     ```bash
     git clone <repo-url>
     ```
   * Re-insert your work into the fresh copy as needed.

3. **Resolve merge conflicts**

   * When merging, **keep all incoming changes**. These updates are essential for the current backend.
   * If conflicts occur in files or directories where you have also made changes:

     * **Create new files or folders** for your work.
     * **Accept the incoming changes only** during conflict resolution.
     * Move or adapt your work into the new files afterwards.

4. **After resolving conflicts**, install updated dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. **Run the server** to confirm that everything works correctly and no errors appear.


## 2. Understanding the Existing Structure

A working pipeline already exists for:

* **Interactive Chat Sessions with Agent**
* **Resume Screening Workflow**

These workflows use graph-based execution. Your modules will follow the same architectural approach, with differences only in the **trigger mechanism**.


## 3. Creating New Modules

Each new module must also be a **graph-based workflow**.

### Use the following guidelines:

* You can **use the Resume Screening workflow as a template**, but adapt it according to your module’s logic and requirements.
* The main difference from the chat-based workflows:

  * **You will not invoke the graph via user input.**
  * Your graph will be triggered by:

    * A system event,
    * A database change, or
    * A custom worker/listener process that detects and responds to changes.

### Project structure

* Follow the general naming patterns and hierarchy already used in the project.
* You may create new folders or files if it helps maintain clarity and organization.
* Keep module separation clean and consistent.


## 4. Contribution Workflow (Very Important)

Follow this process **every time** you begin work and before you push anything:

1. **Before starting work:**

   ```bash
   git pull origin main
   ```

   Ensures you always work on the latest version.

2. **After finishing your changes but before committing:**

   ```bash
   git pull origin main
   ```

   Resolves any last-minute updates before your commit.

3. **Push your changes to a new branch:**

   ```bash
   git checkout -b your-feature-branch
   git push origin your-feature-branch
   ```

4. **Create a Pull Request (PR)**
   Merge into `main` only through PRs.


## 5. Summary

* Always pull before and after working.
* Keep incoming changes when resolving conflicts.
* If your work overlaps a conflicting file, move your work to new files and accept incoming.
* Follow the established structure, using the Resume Screening graph as a reference.
* Each new module is graph-based and triggered by an event or listener.
* Always work on a feature branch and submit PRs.

