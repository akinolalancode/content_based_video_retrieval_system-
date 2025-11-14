# Step 1: Start with an official Python "box"
FROM python:3.9-slim

# =================== THE FIX IS HERE ===================
# Step 1.5: Install system dependencies, including 'git'.
# 'apt-get update' refreshes the list of available packages.
# 'apt-get install -y git' installs the git tool.
# '--no-install-recommends' keeps the installation small.
# '&& rm -rf /var/lib/apt/lists/*' cleans up afterward to keep the box small.
RUN apt-get update && apt-get install -y git --no-install-recommends && rm -rf /var/lib/apt/lists/*
# =================== END OF THE FIX ===================

# Step 2: Set the "working directory" inside the box
WORKDIR /app

# Step 3: Copy our project's "shopping list" into the box
COPY requirements.txt .

# Step 4: Install all the libraries from the shopping list
RUN pip install --no-cache-dir -r requirements.txt

# Step 5: Copy all of our backend code into the box
COPY . .

# Step 6: Tell Docker what command to run when the box starts
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]