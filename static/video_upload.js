// Teacher lesson video upload: browser -> Supabase Storage (signed URL).
// The Flask backend only issues the signed ticket, so large files never pass
// through Vercel's serverless functions.
(function () {
  const box = document.getElementById('video-upload');
  if (!box) return;
  const fileInput = document.getElementById('video-file');
  const btn = document.getElementById('video-upload-btn');
  const status = document.getElementById('video-status');
  const progress = document.getElementById('video-progress');
  const progressBar = document.getElementById('video-progress-bar');
  const hidden = document.getElementById('video_url');
  const current = document.getElementById('video-current');
  const preview = document.getElementById('video-preview');
  const removeBtn = document.getElementById('video-remove');
  const MAX_BYTES = 50 * 1024 * 1024; // Supabase free-tier per-file limit
  let uploading = false;

  function say(msg, isError) {
    status.textContent = msg;
    status.style.color = isError ? '#b91c1c' : '#166534';
  }

  removeBtn.addEventListener('click', function () {
    hidden.value = '';
    preview.src = '';
    current.style.display = 'none';
    say('Video removed. Save the lesson to confirm.');
  });

  btn.addEventListener('click', async function () {
    const file = fileInput.files[0];
    if (!file) { say('Choose a video file first.', true); return; }
    if (file.size > MAX_BYTES) { say('File is over 50 MB. Compress it or use a shorter clip.', true); return; }
    uploading = true;
    btn.disabled = true;
    say('Preparing upload…');
    try {
      // 1. Ask our backend for a signed upload URL.
      const fd = new FormData();
      fd.append('filename', file.name);
      fd.append('csrf_token', box.dataset.csrf);
      const ticketResp = await fetch(box.dataset.ticketUrl, { method: 'POST', body: fd });
      const ticket = await ticketResp.json();
      if (!ticketResp.ok) throw new Error(ticket.error || 'Could not start upload.');

      // 2. PUT the file directly to Supabase with progress reporting.
      await new Promise(function (resolve, reject) {
        const xhr = new XMLHttpRequest();
        xhr.open('PUT', ticket.upload_url);
        xhr.setRequestHeader('Content-Type', file.type || 'video/mp4');
        progress.style.display = 'block';
        xhr.upload.onprogress = function (e) {
          if (e.lengthComputable) {
            const pct = Math.round(e.loaded / e.total * 100);
            progressBar.style.width = pct + '%';
            say('Uploading… ' + pct + '%');
          }
        };
        xhr.onload = function () {
          if (xhr.status >= 200 && xhr.status < 300) resolve();
          else reject(new Error('Upload failed (' + xhr.status + '): ' + xhr.responseText.slice(0, 200)));
        };
        xhr.onerror = function () { reject(new Error('Network error during upload.')); };
        xhr.send(file);
      });

      // 3. Store the public URL in the form; teacher saves the lesson to persist it.
      hidden.value = ticket.public_url;
      preview.src = ticket.public_url;
      current.style.display = 'block';
      say('Upload complete! Click "Save lesson" to attach it to this lesson.');
    } catch (err) {
      say(err.message, true);
    } finally {
      uploading = false;
      btn.disabled = false;
      progress.style.display = 'none';
      progressBar.style.width = '0%';
    }
  });

  // Prevent saving mid-upload (the hidden URL wouldn't be set yet).
  const form = box.closest('form');
  form.addEventListener('submit', function (e) {
    if (uploading) { e.preventDefault(); say('Wait for the upload to finish before saving.', true); }
  });

  // ---------- PDF upload (same signed-URL pattern) ----------
  const pdfBox = document.getElementById('pdf-upload');
  if (!pdfBox) return;
  const pdfFileInput = document.getElementById('pdf-file');
  const pdfBtn = document.getElementById('pdf-upload-btn');
  const pdfStatus = document.getElementById('pdf-status');
  const pdfProgress = document.getElementById('pdf-progress');
  const pdfProgressBar = document.getElementById('pdf-progress-bar');
  const pdfHidden = document.getElementById('pdf_url');
  const pdfCurrent = document.getElementById('pdf-current');
  const pdfRemoveBtn = document.getElementById('pdf-remove');
  const PDF_MAX_BYTES = 20 * 1024 * 1024; // 20 MB
  let pdfUploading = false;

  function pdfSay(msg, isError) {
    pdfStatus.textContent = msg;
    pdfStatus.style.color = isError ? '#b91c1c' : '#166534';
  }

  pdfRemoveBtn.addEventListener('click', function () {
    pdfHidden.value = '';
    pdfCurrent.style.display = 'none';
    pdfSay('PDF removed. Save the lesson to confirm.');
  });

  pdfBtn.addEventListener('click', async function () {
    const file = pdfFileInput.files[0];
    if (!file) { pdfSay('Choose a PDF file first.', true); return; }
    if (file.size > PDF_MAX_BYTES) { pdfSay('File is over 20 MB. Compress it first.', true); return; }
    if (file.type && !file.type.includes('pdf') && !file.name.toLowerCase().endsWith('.pdf')) {
      pdfSay('Please select a PDF file.', true); return;
    }
    pdfUploading = true;
    pdfBtn.disabled = true;
    pdfSay('Preparing upload…');
    try {
      const fd = new FormData();
      fd.append('filename', file.name);
      fd.append('csrf_token', pdfBox.dataset.csrf);
      const ticketResp = await fetch(pdfBox.dataset.ticketUrl, { method: 'POST', body: fd });
      const ticket = await ticketResp.json();
      if (!ticketResp.ok) throw new Error(ticket.error || 'Could not start upload.');

      await new Promise(function (resolve, reject) {
        const xhr = new XMLHttpRequest();
        xhr.open('PUT', ticket.upload_url);
        xhr.setRequestHeader('Content-Type', 'application/pdf');
        pdfProgress.style.display = 'block';
        xhr.upload.onprogress = function (e) {
          if (e.lengthComputable) {
            const pct = Math.round(e.loaded / e.total * 100);
            pdfProgressBar.style.width = pct + '%';
            pdfSay('Uploading… ' + pct + '%');
          }
        };
        xhr.onload = function () {
          if (xhr.status >= 200 && xhr.status < 300) resolve();
          else reject(new Error('Upload failed (' + xhr.status + '): ' + xhr.responseText.slice(0, 200)));
        };
        xhr.onerror = function () { reject(new Error('Network error during upload.')); };
        xhr.send(file);
      });

      pdfHidden.value = ticket.public_url;
      pdfCurrent.style.display = 'block';
      pdfSay('Upload complete! Click "Save lesson" to attach it to this lesson.');
    } catch (err) {
      pdfSay(err.message, true);
    } finally {
      pdfUploading = false;
      pdfBtn.disabled = false;
      pdfProgress.style.display = 'none';
      pdfProgressBar.style.width = '0%';
    }
  });

  // Prevent saving mid-PDF-upload.
  form.addEventListener('submit', function (e) {
    if (pdfUploading) { e.preventDefault(); pdfSay('Wait for the PDF upload to finish before saving.', true); }
  });
})();
