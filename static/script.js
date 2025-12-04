document.addEventListener('DOMContentLoaded', () => {
    const urlInput = document.getElementById('urlInput');
    const downloadBtn = document.getElementById('downloadBtn');
    const statusDiv = document.getElementById('status');
    const previewDiv = document.getElementById('preview');
    const thumbnailImg = document.getElementById('thumbnail');
    const videoTitle = document.getElementById('videoTitle');
    const videoAuthor = document.getElementById('videoAuthor');
    const typeInputs = document.getElementsByName('type');

    const formatSelect = document.getElementById('formatSelect');
    const formatSelectionDiv = document.getElementById('format-selection');

    let currentInfo = null;

    // Debounce function for URL input
    let timeout = null;
    urlInput.addEventListener('input', () => {
        clearTimeout(timeout);
        const url = urlInput.value.trim();
        if (url) {
            timeout = setTimeout(() => fetchInfo(url), 500);
        } else {
            previewDiv.style.display = 'none';
            formatSelectionDiv.style.display = 'none';
            currentInfo = null;
        }
    });

    // Toggle format dropdown based on type
    for (const input of typeInputs) {
        input.addEventListener('change', () => {
            updateFormatDropdown();
        });
    }

    function updateFormatDropdown() {
        if (!currentInfo) return;

        const type = document.querySelector('input[name="type"]:checked').value;
        formatSelect.innerHTML = '<option value="">Best Quality (Auto)</option>';

        let formats = [];
        if (type === 'video') {
            formats = currentInfo.video_formats || [];
        } else {
            formats = currentInfo.audio_formats || [];
        }

        if (formats.length > 0) {
            formats.forEach(f => {
                const option = document.createElement('option');
                option.value = f.format_id;
                option.textContent = f.label;
                formatSelect.appendChild(option);
            });
            formatSelectionDiv.style.display = 'block';
        } else {
            // If no specific formats found (e.g. for some sites), hide dropdown but still allow download
            formatSelectionDiv.style.display = 'none';
        }
    }

    async function fetchInfo(url) {
        statusDiv.textContent = 'Fetching info...';
        const formData = new FormData();
        formData.append('url', url);

        try {
            const response = await fetch('/api/info', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error('Failed to fetch info');

            const data = await response.json();
            currentInfo = data;

            thumbnailImg.src = data.thumbnail || ''; // Handle missing thumbnail gracefully
            videoTitle.textContent = data.title;
            videoAuthor.textContent = data.uploader;
            previewDiv.style.display = 'block';
            statusDiv.textContent = '';

            updateFormatDropdown();

        } catch (error) {
            console.error(error);
            statusDiv.textContent = 'Could not fetch video info. Check URL.';
            previewDiv.style.display = 'none';
            formatSelectionDiv.style.display = 'none';
            currentInfo = null;
        }
    }

    downloadBtn.addEventListener('click', async () => {
        const url = urlInput.value.trim();
        if (!url) {
            statusDiv.textContent = 'Please enter a URL';
            return;
        }

        let type = 'video';
        for (const input of typeInputs) {
            if (input.checked) {
                type = input.value;
                break;
            }
        }

        statusDiv.innerHTML = '<div class="loader"></div> Downloading... This might take a moment.';
        downloadBtn.disabled = true;

        const formData = new FormData();
        formData.append('url', url);
        formData.append('type', type);

        if (type === 'video') {
            const formatId = formatSelect.value;
            if (formatId) {
                formData.append('format_id', formatId);
            }
        }

        try {
            const response = await fetch('/api/download', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errText = await response.text();
                throw new Error(errText || 'Download failed');
            }

            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = downloadUrl;

            // Try to get filename from header or fallback
            const contentDisposition = response.headers.get('Content-Disposition');
            let filename = 'download';
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
                if (filenameMatch && filenameMatch.length === 2)
                    filename = filenameMatch[1];
            }
            if (filename === 'download') {
                // Fallback extension
                filename = type === 'audio' ? 'audio.mp3' : 'video.mp4';
            }

            a.download = filename;
            document.body.appendChild(a);
            a.click();
            a.remove();
            window.URL.revokeObjectURL(downloadUrl);
            statusDiv.textContent = 'Download complete!';
        } catch (error) {
            console.error(error);
            statusDiv.textContent = 'Error: ' + error.message;
        } finally {
            downloadBtn.disabled = false;
        }
    });
});
