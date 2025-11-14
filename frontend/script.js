// ==========================================================
//          SCRIPT.JS (Final Simplified & Corrected Version)
// ==========================================================

document.addEventListener('DOMContentLoaded', () => {
    // --- 1. Get HTML Elements ---
    const searchInput = document.getElementById('searchInput');
    const searchTypeSelect = document.getElementById('searchType');
    const searchButton = document.getElementById('searchButton');
    const imageUploadInput = document.getElementById('imageUploadInput');
    const imageUploadButton = document.getElementById('imageUploadButton');
    const fileNameSpan = document.getElementById('fileName');
    const statusIndicator = document.getElementById('statusIndicator');
    const resultsContainer = document.getElementById('resultsContainer');
    const videoModal = document.getElementById('videoModal');
    const videoPlayer = document.getElementById('videoPlayer');
    const closeModalButton = document.querySelector('.close-button');
    const API_BASE_URL = 'http://127.0.0.1:8000';

    // --- 2. Setup Event Listeners ---
    searchButton.addEventListener('click', performSearch);
    searchInput.addEventListener('keyup', e => { if (e.key === 'Enter') performSearch(); });
    imageUploadButton.addEventListener('click', () => imageUploadInput.click());
    imageUploadInput.addEventListener('change', () => {
        const file = imageUploadInput.files[0];
        if (file) {
            fileNameSpan.textContent = file.name;
            performImageSearch(file);
        }
    });
    closeModalButton.addEventListener('click', hideVideoModal);
    window.addEventListener('click', e => { if (e.target === videoModal) hideVideoModal(); });

    // --- 3. Core Search Functions (These are correct) ---
    async function performSearch() {
        const query = searchInput.value;
        const type = searchTypeSelect.value;
        if (!query) {
            alert('Please enter a search query.');
            return;
        }
        showLoading('Searching...');
        const requestBody = { top_k: 5 };
        if (type === 'text') requestBody.query_text = query;
        else if (type === 'object') requestBody.object_name = query;
        else if (type === 'spoken_text') requestBody.spoken_text = query;
        else if (type === 'visible_text') requestBody.visible_text = query;
        
        try {
            const response = await fetch(`${API_BASE_URL}/search/combined`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(requestBody)
            });
            if (!response.ok) throw new Error(`Server error: ${response.statusText}`);
            const results = await response.json();
            displayResults(results);
        } catch (error) {
            showError('An error occurred during search.');
            console.error(error);
        }
    }

    async function performImageSearch(file) {
        showLoading('Searching with image...');
        const formData = new FormData();
        formData.append('file', file);
        try {
            const response = await fetch(`${API_BASE_URL}/search/image?top_k=5`, {
                method: 'POST',
                body: formData
            });
            if (!response.ok) throw new Error(`Server error: ${response.statusText}`);
            const results = await response.json();
            displayResults(results);
        } catch (error) {
            showError('An error occurred during image search.');
            console.error(error);
        }
    }

    // --- 4. UI Helper Functions (These are correct) ---
    function displayResults(results) {
        hideStatus();
        resultsContainer.innerHTML = '';
        if (results.length === 0) {
            showStatus('No results found.');
            return;
        }
        results.forEach(result => {
            const resultItem = document.createElement('div');
            resultItem.className = 'result-item';
            const keyframeFilename = result.keyframe_path.split(/[\\/]/).pop();
            const videoNameNoExt = result.video_name.split('.')[0];
            const imageUrl = `${API_BASE_URL}/keyframes/${videoNameNoExt}/${keyframeFilename}`;
            resultItem.innerHTML = `<div class="result-image"><img src="${imageUrl}" alt="Scene from ${result.video_name}"></div><div class="result-info"><h3>${result.video_name} (Scene ${result.scene_number})</h3><p><strong>Time:</strong> ${result.start_time.toFixed(2)}s - ${result.end_time.toFixed(2)}s</p><p><strong>Score:</strong> ${result.score.toFixed(4)}</p></div>`;
            resultItem.addEventListener('click', () => showVideoModal(result));
            resultsContainer.appendChild(resultItem);
        });
    }
    function showLoading(message) { statusIndicator.textContent = message; statusIndicator.className = 'status-indicator'; resultsContainer.innerHTML = ''; }
    function showError(message) { statusIndicator.textContent = message; statusIndicator.className = 'status-indicator error'; }
    function showStatus(message) { statusIndicator.textContent = message; statusIndicator.className = 'status-indicator'; }
    function hideStatus() { statusIndicator.className = 'hidden'; }

    // --- 5. Video Playback Modal Functions ---
    // ================= THE FIX IS HERE =================
    function showVideoModal(result) {
        // Construct the URL with the media fragment. The browser will handle the rest.
        const videoUrl = `${API_BASE_URL}/videos/${result.video_name}#t=${result.start_time},${result.end_time}`;
        
        console.log(`Playing video from URL: ${videoUrl}`); // Helpful for debugging

        videoPlayer.src = videoUrl;
        videoModal.classList.remove('hidden');
        
        // We need to wait for the video metadata to load before playing to ensure it seeks correctly.
        videoPlayer.addEventListener('loadedmetadata', () => {
            videoPlayer.play();
        }, { once: true }); // { once: true } makes sure this event listener is removed after it runs
    }
    // ================= END OF THE FIX =================

    function hideVideoModal() {
        videoModal.classList.add('hidden');
        videoPlayer.pause();
        videoPlayer.src = ''; // Clear the source to stop buffering
    }
});