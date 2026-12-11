# Business Lead Finder

A local desktop-browser application built with **Python** and **Streamlit** to discover local businesses using the **Google Places API (New)** and optionally extract publicly published contact emails from business websites.

## Features

- **Business Search**: Search by location (city, area, PIN code, or full address), business category (or custom category), optional keyword, and radius (1–25 km).
- **Google Places API (New)**: Supports Text Search (with pagination), Nearby Search, and Place Details using minimal FieldMasks.
- **Public Email Discovery (Optional)**: Visits business websites, checks `robots.txt`, protects against SSRF (blocks private IPs, localhost, and cloud metadata endpoints), extracts `mailto:` and visible emails, and marks them as `Unverified` with source URLs.
- **Results Table & Filters**: Search within results, sort by rating, and filter by phone, website, or discovered email.
- **Interactive Map View**: Displays discovered businesses on an OpenStreetMap map.
- **Compliant Export**: Export eligible contact records to CSV or Excel (`.xlsx`) with source URLs and collection timestamps.

---

## How to Run This Application Yourself (Windows)

### 1. Open PowerShell in the Project Folder
Open PowerShell and navigate to the project directory:
```powershell
cd "d:\Aurora Tech website\My own Lead system"
```

### 2. Install Dependencies (First Time Only)
If you haven't installed the required Python packages yet:
```powershell
& "$env:LocalAppData\Programs\Python\Python312\python.exe" -m pip install -r requirements.txt
```
*(If `pip` is already in your PATH, you can simply run `pip install -r requirements.txt`.)*

### 3. Configure Your Google Places API Key
1. Open the `.env` file in this folder.
2. Replace `YOUR_API_KEY_HERE` with your actual Google Places API (New) key:
   ```env
   GOOGLE_PLACES_API_KEY=your_actual_api_key
   ```
3. Save the file.

### 4. Start the Application
Run:
```powershell
& "$env:LocalAppData\Programs\Python\Python312\python.exe" -m streamlit run app.py
```
*(If `streamlit` is already in your PATH, you can simply run `streamlit run app.py`.)*

Your default browser will open automatically at:
**http://localhost:8501**

To stop the app, press `Ctrl + C` in the PowerShell window.

---

## Running Unit Tests (Optional)
```powershell
& "$env:LocalAppData\Programs\Python\Python312\python.exe" -m pytest -v
```
