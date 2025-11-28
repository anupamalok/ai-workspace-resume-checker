// API endpoints for the local server
const API_URL = 'http://localhost:8001/api/match';
const API_UPLOAD_URL = 'http://localhost:8001/api/match-upload';

// DOM elements - Find Resumes tab
const jobDescriptionTextarea = document.getElementById('jobDescription');
const extractBtn = document.getElementById('extractBtn');
const clearBtn = document.getElementById('clearBtn');
const matchBtn = document.getElementById('matchBtn');
const statusDiv = document.getElementById('status');
const loadingDiv = document.getElementById('loading');
const resultsDiv = document.getElementById('results');
const resultsList = document.getElementById('resultsList');
const emptyState = document.getElementById('emptyState');

// DOM elements - Check My Resume tab
const tabFind = document.getElementById('tabFind');
const tabCheck = document.getElementById('tabCheck');
const contentFind = document.getElementById('contentFind');
const contentCheck = document.getElementById('contentCheck');
const jobDescriptionCheck = document.getElementById('jobDescriptionCheck');
const extractBtnCheck = document.getElementById('extractBtnCheck');
const clearBtnCheck = document.getElementById('clearBtnCheck');
const resumeFile = document.getElementById('resumeFile');
const fileUpload = document.getElementById('fileUpload');
const fileName = document.getElementById('fileName');
const checkBtn = document.getElementById('checkBtn');
const loadingCheck = document.getElementById('loadingCheck');
const resultsCheck = document.getElementById('resultsCheck');
const singleMatchResult = document.getElementById('singleMatchResult');
const emptyStateCheck = document.getElementById('emptyStateCheck');

// Store resume data for improvement
let currentResumeData = {
    text: null,
    jobDescription: null,
    suggestions: null
};

// Show status message
function showStatus(message, type = 'info') {
    statusDiv.textContent = message;
    statusDiv.className = `status ${type}`;
    statusDiv.style.display = 'block';
    setTimeout(() => {
        statusDiv.style.display = 'none';
    }, 5000);
}

// Extract job description from current page
extractBtn.addEventListener('click', async () => {
    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        
        if (!tab || !tab.id) {
            showStatus('Could not access current tab. Please try again.', 'error');
            return;
        }
        
        // Check if scripting API is available
        if (!chrome.scripting || !chrome.scripting.executeScript) {
            showStatus('Scripting permission not available. Please reload the extension.', 'error');
            return;
        }
        
        chrome.scripting.executeScript({
            target: { tabId: tab.id },
            function: extractJobDescription
        }, (results) => {
            if (chrome.runtime.lastError) {
                showStatus('Error: ' + chrome.runtime.lastError.message, 'error');
                return;
            }
            
            if (results && results[0] && results[0].result) {
                const extractedText = results[0].result.trim();
                if (extractedText.length > 50) {
                    jobDescriptionTextarea.value = extractedText;
                    showStatus('Job description extracted from page!', 'success');
                } else {
                    showStatus('Extracted text is too short. Please paste manually or try a different page.', 'error');
                }
            } else {
                showStatus('Could not extract job description. Please paste it manually.', 'error');
            }
        });
    } catch (error) {
        showStatus('Error extracting text: ' + error.message, 'error');
        console.error('Extraction error:', error);
    }
});

// Function to extract job description (runs in page context)
function extractJobDescription() {
    try {
        // Try to find common job description selectors (ordered by specificity)
        const selectors = [
            '[class*="job-description"]',
            '[class*="jobDescription"]',
            '[id*="job-description"]',
            '[id*="jobDescription"]',
            '[data-testid*="job-description"]',
            '[data-testid*="description"]',
            'section[class*="description"]',
            'div[class*="description"]',
            'article',
            'main',
            '[role="main"]',
            '.content',
            '.main-content'
        ];
        
        for (const selector of selectors) {
            try {
                const elements = document.querySelectorAll(selector);
                for (const element of elements) {
                    const text = element.innerText || element.textContent;
                    if (text && text.trim().length > 200) {
                        // Filter out navigation and header/footer content
                        const cleanText = text.trim()
                            .replace(/\s+/g, ' ')
                            .replace(/\n{3,}/g, '\n\n');
                        if (cleanText.length > 200) {
                            return cleanText;
                        }
                    }
                }
            } catch (e) {
                // Continue to next selector
                continue;
            }
        }
        
        // Fallback: get text from body, but exclude common non-content elements
        const body = document.body;
        if (body) {
            // Clone body to avoid modifying the original
            const clone = body.cloneNode(true);
            
            // Remove common non-content elements
            const elementsToRemove = clone.querySelectorAll('nav, header, footer, script, style, noscript, iframe, .nav, .header, .footer, .sidebar, .menu');
            elementsToRemove.forEach(el => el.remove());
            
            const text = clone.innerText || clone.textContent || '';
            if (text && text.trim().length > 200) {
                return text.trim().replace(/\s+/g, ' ').replace(/\n{3,}/g, '\n\n');
            }
        }
        
        // Last resort: return body text
        return (document.body.innerText || document.body.textContent || '').trim();
    } catch (error) {
        // If all else fails, return body text
        return (document.body.innerText || document.body.textContent || '').trim();
    }
}

// Clear textarea
clearBtn.addEventListener('click', () => {
    jobDescriptionTextarea.value = '';
    resultsDiv.style.display = 'none';
    emptyState.style.display = 'block';
    showStatus('Cleared', 'info');
});

// Match resumes
matchBtn.addEventListener('click', async () => {
    const jobDescription = jobDescriptionTextarea.value.trim();
    
    if (!jobDescription) {
        showStatus('Please enter a job description', 'error');
        return;
    }
    
    if (jobDescription.length < 50) {
        showStatus('Job description is too short. Please provide more details.', 'error');
        return;
    }
    
    // Show loading state
    loadingDiv.style.display = 'block';
    resultsDiv.style.display = 'none';
    emptyState.style.display = 'none';
    matchBtn.disabled = true;
    
    try {
        const response = await fetch(API_URL, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ job_description: jobDescription })
        });
        
        if (!response.ok) {
            let errorMessage = `Server error: ${response.status}`;
            try {
                const errorData = await response.json();
                errorMessage = errorData.detail || errorData.message || errorMessage;
            } catch (e) {
                // If response is not JSON, use status text
                errorMessage = response.statusText || errorMessage;
            }
            throw new Error(errorMessage);
        }
        
        const data = await response.json();
        
        // Display results
        displayResults(data);
        showStatus(`Found ${data.total_resumes_found} matching resumes!`, 'success');
        
    } catch (error) {
        let errorMsg = error.message;
        if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
            errorMsg = 'Cannot connect to server. Make sure the server is running on http://localhost:8001';
        } else if (error.message.includes('404') || error.message.includes('Not Found')) {
            errorMsg = 'Endpoint not found. Please check if the server is running the latest version.';
        }
        showStatus(`Error: ${errorMsg}`, 'error');
        console.error('Error:', error);
    } finally {
        loadingDiv.style.display = 'none';
        matchBtn.disabled = false;
    }
});

// Display matching results
function displayResults(data) {
    if (!data.top_matches || data.top_matches.length === 0) {
        resultsList.innerHTML = '<p style="text-align: center; color: #999; padding: 20px;">No matches found.</p>';
        resultsDiv.style.display = 'block';
        emptyState.style.display = 'none';
        return;
    }
    
    resultsList.innerHTML = '';
    
    data.top_matches.forEach((match, index) => {
        const matchCard = document.createElement('div');
        matchCard.className = 'match-card';
        
        const rankEmoji = ['🥇', '🥈', '🥉'][index] || '🏆';
        
        const normalizedScore = match.normalized_score !== undefined ? match.normalized_score : 
            Math.min(100, (match.match_score / 10.0) * 100).toFixed(1);
        
        // Color code based on score
        let scoreColor = '#667eea';
        if (normalizedScore >= 80) scoreColor = '#28a745'; // Green for excellent
        else if (normalizedScore >= 60) scoreColor = '#17a2b8'; // Blue for good
        else if (normalizedScore >= 40) scoreColor = '#ffc107'; // Yellow for moderate
        else scoreColor = '#dc3545'; // Red for weak
        
        matchCard.innerHTML = `
            <div class="match-header">
                <span class="match-title">${rankEmoji} ${match.resume}</span>
                <span class="match-score" style="background: ${scoreColor};">
                    <span class="percentage">${normalizedScore}%</span>
                    <span class="raw-score">raw: ${match.match_score}</span>
                </span>
            </div>
            <div class="match-explanation">
                <strong>Why this match:</strong><br>
                ${match.explanation || 'Strong match based on similarity.'}
            </div>
            <div class="match-chunks">
                <strong>Matching sections:</strong> ${match.num_matching_chunks}
                ${match.top_chunks && match.top_chunks.length > 0 ? `
                    <div style="margin-top: 8px; font-size: 10px; color: #aaa;">
                        ${match.top_chunks.map((chunk, i) => 
                            `[${i+1}] ${chunk.content.substring(0, 100)}...`
                        ).join('<br>')}
                    </div>
                ` : ''}
            </div>
        `;
        
        resultsList.appendChild(matchCard);
    });
    
    resultsDiv.style.display = 'block';
    emptyState.style.display = 'none';
}

// Check server connection on load
async function checkServer() {
    try {
        const response = await fetch('http://localhost:8001/health', {
            method: 'GET',
            signal: AbortSignal.timeout(2000)
        });
        if (response.ok) {
            const data = await response.json();
            showStatus('✓ Connected to server', 'success');
        } else {
            showStatus(`⚠ Server returned error: ${response.status}`, 'error');
        }
    } catch (error) {
        if (error.name === 'AbortError' || error.message.includes('Failed to fetch')) {
            showStatus('⚠ Server not running. Start it with: python server.py', 'error');
        } else {
            showStatus(`⚠ Connection error: ${error.message}`, 'error');
        }
    }
}

// Tab switching
tabFind.addEventListener('click', () => {
    tabFind.classList.add('active');
    tabCheck.classList.remove('active');
    contentFind.classList.add('active');
    contentCheck.classList.remove('active');
});

tabCheck.addEventListener('click', () => {
    tabCheck.classList.add('active');
    tabFind.classList.remove('active');
    contentCheck.classList.add('active');
    contentFind.classList.remove('active');
});

// File upload handling
let selectedFile = null;

resumeFile.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
        selectedFile = file;
        fileName.textContent = `📄 ${file.name}`;
        fileName.style.display = 'block';
    }
});

// Drag and drop
fileUpload.addEventListener('dragover', (e) => {
    e.preventDefault();
    fileUpload.classList.add('dragover');
});

fileUpload.addEventListener('dragleave', () => {
    fileUpload.classList.remove('dragover');
});

fileUpload.addEventListener('drop', (e) => {
    e.preventDefault();
    fileUpload.classList.remove('dragover');
    
    const file = e.dataTransfer.files[0];
    if (file && (file.type === 'application/pdf' || 
                 file.name.endsWith('.docx') || 
                 file.name.endsWith('.txt'))) {
        selectedFile = file;
        resumeFile.files = e.dataTransfer.files;
        fileName.textContent = `📄 ${file.name}`;
        fileName.style.display = 'block';
    } else {
        showStatus('Please upload a PDF, DOCX, or TXT file', 'error');
    }
});

// Extract job description for Check My Resume tab
extractBtnCheck.addEventListener('click', async () => {
    try {
        const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
        
        if (!tab || !tab.id) {
            showStatus('Could not access current tab. Please try again.', 'error');
            return;
        }
        
        if (!chrome.scripting || !chrome.scripting.executeScript) {
            showStatus('Scripting permission not available. Please reload the extension.', 'error');
            return;
        }
        
        chrome.scripting.executeScript({
            target: { tabId: tab.id },
            function: extractJobDescription
        }, (results) => {
            if (chrome.runtime.lastError) {
                showStatus('Error: ' + chrome.runtime.lastError.message, 'error');
                return;
            }
            
            if (results && results[0] && results[0].result) {
                const extractedText = results[0].result.trim();
                if (extractedText.length > 50) {
                    jobDescriptionCheck.value = extractedText;
                    showStatus('Job description extracted from page!', 'success');
                } else {
                    showStatus('Extracted text is too short. Please paste manually or try a different page.', 'error');
                }
            } else {
                showStatus('Could not extract job description. Please paste it manually.', 'error');
            }
        });
    } catch (error) {
        showStatus('Error extracting text: ' + error.message, 'error');
        console.error('Extraction error:', error);
    }
});

// Clear for Check My Resume tab
clearBtnCheck.addEventListener('click', () => {
    jobDescriptionCheck.value = '';
    resumeFile.value = '';
    selectedFile = null;
    fileName.style.display = 'none';
    resultsCheck.style.display = 'none';
    emptyStateCheck.style.display = 'block';
    showStatus('Cleared', 'info');
});

// Check resume match
checkBtn.addEventListener('click', async () => {
    const jobDescription = jobDescriptionCheck.value.trim();
    
    if (!jobDescription) {
        showStatus('Please enter a job description', 'error');
        return;
    }
    
    if (jobDescription.length < 50) {
        showStatus('Job description is too short. Please provide more details.', 'error');
        return;
    }
    
    if (!selectedFile) {
        showStatus('Please upload your resume file', 'error');
        return;
    }
    
    // Validate file size (10MB limit)
    if (selectedFile.size > 10 * 1024 * 1024) {
        showStatus('File size exceeds 10MB limit', 'error');
        return;
    }
    
    // Show loading state
    loadingCheck.style.display = 'block';
    resultsCheck.style.display = 'none';
    emptyStateCheck.style.display = 'none';
    checkBtn.disabled = true;
    
        try {
            // Create FormData for file upload
            const formData = new FormData();
            formData.append('file', selectedFile);
            formData.append('job_description', jobDescription);
            
            const response = await fetch(API_UPLOAD_URL, {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ detail: `Server error: ${response.status}` }));
                throw new Error(errorData.detail || `Server error: ${response.status}`);
            }
            
            const data = await response.json();
            
            // Store resume data for improvement
            currentResumeData.jobDescription = jobDescription;
            if (data.resume_text) {
                currentResumeData.text = data.resume_text;
            }
            
            // Display result
            displaySingleMatch(data);
            showStatus('Resume analyzed successfully!', 'success');
        
    } catch (error) {
        let errorMsg = error.message;
        if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
            errorMsg = 'Cannot connect to server. Make sure the server is running on http://localhost:8001';
        } else if (error.message.includes('404') || error.message.includes('Not Found')) {
            errorMsg = 'Endpoint not found. Please check if the server is running the latest version.';
        }
        showStatus(`Error: ${errorMsg}`, 'error');
        console.error('Error:', error);
    } finally {
        loadingCheck.style.display = 'none';
        checkBtn.disabled = false;
    }
});

// Display single resume match result
function displaySingleMatch(data) {
    const normalizedScore = data.normalized_score || 0;
    
    // Color code based on score
    let scoreColor = '#667eea';
    if (normalizedScore >= 80) scoreColor = '#28a745'; // Green for excellent
    else if (normalizedScore >= 60) scoreColor = '#17a2b8'; // Blue for good
    else if (normalizedScore >= 40) scoreColor = '#ffc107'; // Yellow for moderate
    else scoreColor = '#dc3545'; // Red for weak
    
    // Store resume data for improvement
    if (data.suggestions && data.suggestions.length > 0) {
        currentResumeData.suggestions = data.suggestions;
        currentResumeData.jobDescription = jobDescriptionCheck.value.trim();
    }
    
    // Build suggestions HTML if available
    let suggestionsHTML = '';
    let improveButtonHTML = '';
    if (data.suggestions && data.suggestions.length > 0) {
        suggestionsHTML = `
            <div class="suggestions-box" style="margin-top: 20px; padding: 15px; background: #fff3cd; border-left: 4px solid #ffc107; border-radius: 5px;">
                <strong style="color: #856404; display: block; margin-bottom: 10px;">💡 Suggestions to Improve Your Match Score:</strong>
                <ul style="margin: 0; padding-left: 20px; color: #856404;">
                    ${data.suggestions.map(s => `<li style="margin-bottom: 8px;">${s}</li>`).join('')}
                </ul>
                <button id="improveResumeBtn" style="margin-top: 15px; padding: 10px 20px; background: #667eea; color: white; border: none; border-radius: 5px; cursor: pointer; font-weight: 600; width: 100%;">
                    ✨ Generate Improved Resume
                </button>
            </div>
        `;
    }
    
    singleMatchResult.innerHTML = `
        <div class="single-match-result">
            <h2 style="margin-bottom: 10px;">Your Match Score</h2>
            <div class="single-match-score" style="color: ${scoreColor};">
                ${normalizedScore}%
            </div>
            <div style="font-size: 12px; color: #999; margin-bottom: 20px;">
                Raw similarity: ${data.match_score.toFixed(4)}
            </div>
            <div class="single-match-explanation">
                <strong>Analysis:</strong><br>
                ${data.explanation || 'No explanation available.'}
            </div>
            ${suggestionsHTML}
        </div>
    `;
    
    resultsCheck.style.display = 'block';
    emptyStateCheck.style.display = 'none';
    
    // Add event listener for improve button if it exists
    const improveBtn = document.getElementById('improveResumeBtn');
    if (improveBtn) {
        improveBtn.addEventListener('click', generateImprovedResume);
    }
}

// Generate improved resume
async function generateImprovedResume() {
    if (!currentResumeData.suggestions || !currentResumeData.jobDescription) {
        showStatus('Missing data. Please check your resume again.', 'error');
        return;
    }
    
    // Get resume text - should be available from the match response
    if (!currentResumeData.text) {
        showStatus('Resume text not available. Please check your resume again.', 'error');
        return;
    }
    
    const improveBtn = document.getElementById('improveResumeBtn');
    if (improveBtn) {
        improveBtn.disabled = true;
        improveBtn.textContent = '⏳ Generating...';
    }
    
    try {
        const response = await fetch('http://localhost:8001/api/improve-resume', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                job_description: currentResumeData.jobDescription,
                resume_text: currentResumeData.text,
                suggestions: currentResumeData.suggestions
            })
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ detail: `Server error: ${response.status}` }));
            throw new Error(errorData.detail || `Server error: ${response.status}`);
        }
        
        const data = await response.json();
        displayImprovedResume(data.improved_resume, data);
        
        // Show score improvement if available
        if (data.improved_score !== undefined && data.original_score !== undefined) {
            const improvement = data.improved_score - data.original_score;
            if (improvement > 0) {
                showStatus(`✓ Score improved from ${data.original_score}% to ${data.improved_score}% (+${improvement.toFixed(1)}%)!`, 'success');
            } else if (improvement < 0) {
                showStatus(`⚠ Score decreased to ${data.improved_score}%. The improved version may need manual review.`, 'error');
            } else {
                showStatus('Improved resume generated. Score maintained.', 'info');
            }
        } else {
            showStatus('Improved resume generated successfully!', 'success');
        }
        
    } catch (error) {
        showStatus(`Error: ${error.message}`, 'error');
        console.error('Error:', error);
    } finally {
        if (improveBtn) {
            improveBtn.disabled = false;
            improveBtn.textContent = '✨ Generate Improved Resume';
        }
    }
}

// Display improved resume
function displayImprovedResume(improvedText, data = {}) {
    // Create or update improved resume section
    let improvedSection = document.getElementById('improvedResumeSection');
    if (!improvedSection) {
        improvedSection = document.createElement('div');
        improvedSection.id = 'improvedResumeSection';
        improvedSection.style.marginTop = '20px';
        singleMatchResult.appendChild(improvedSection);
    }
    
    // Show score comparison if available
    let scoreInfo = '';
    if (data.improved_score !== undefined && data.original_score !== undefined) {
        const improvement = data.improved_score - data.original_score;
        const scoreColor = improvement > 0 ? '#28a745' : improvement < 0 ? '#dc3545' : '#17a2b8';
        const scoreIcon = improvement > 0 ? '📈' : improvement < 0 ? '📉' : '➡️';
        scoreInfo = `
            <div style="margin-bottom: 10px; padding: 8px; background: ${improvement > 0 ? '#d4edda' : improvement < 0 ? '#f8d7da' : '#d1ecf1'}; border-radius: 3px; font-size: 12px;">
                ${scoreIcon} Score: ${data.original_score}% → ${data.improved_score}% 
                ${improvement > 0 ? `(+${improvement.toFixed(1)}%)` : improvement < 0 ? `(${improvement.toFixed(1)}%)` : '(no change)'}
            </div>
        `;
    }
    
    improvedSection.innerHTML = `
        <div style="background: #d1ecf1; border-left: 4px solid #17a2b8; border-radius: 5px; padding: 15px; margin-top: 20px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                <strong style="color: #0c5460;">✨ Improved Resume:</strong>
                <div style="display: flex; gap: 5px;">
                    <button id="copyImprovedBtn" style="padding: 5px 15px; background: #17a2b8; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 12px;">
                        📋 Copy Text
                    </button>
                    <button id="downloadTxtBtn" style="padding: 5px 15px; background: #6c757d; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 12px;">
                        💾 TXT
                    </button>
                    <button id="downloadPdfBtn" style="padding: 5px 15px; background: #dc3545; color: white; border: none; border-radius: 3px; cursor: pointer; font-size: 12px; font-weight: 600;">
                        📄 PDF
                    </button>
                </div>
            </div>
            ${scoreInfo}
            <textarea id="improvedResumeText" readonly style="width: 100%; min-height: 300px; padding: 10px; border: 1px solid #bee5eb; border-radius: 5px; font-family: monospace; font-size: 11px; resize: vertical; background: white;">${improvedText}</textarea>
        </div>
    `;
    
    // Add event listeners
    const copyBtn = document.getElementById('copyImprovedBtn');
    const downloadTxtBtn = document.getElementById('downloadTxtBtn');
    const downloadPdfBtn = document.getElementById('downloadPdfBtn');
    const textarea = document.getElementById('improvedResumeText');
    
    if (copyBtn) {
        copyBtn.addEventListener('click', () => {
            textarea.select();
            document.execCommand('copy');
            showStatus('Improved resume copied to clipboard!', 'success');
        });
    }
    
    if (downloadTxtBtn) {
        downloadTxtBtn.addEventListener('click', () => {
            const blob = new Blob([improvedText], { type: 'text/plain' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'improved_resume.txt';
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
            showStatus('Improved resume (TXT) downloaded!', 'success');
        });
    }
    
    if (downloadPdfBtn) {
        downloadPdfBtn.addEventListener('click', async () => {
            downloadPdfBtn.disabled = true;
            downloadPdfBtn.textContent = '⏳ Generating PDF...';
            
            try {
                const response = await fetch('http://localhost:8001/api/improve-resume-pdf', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        job_description: currentResumeData.jobDescription,
                        resume_text: currentResumeData.text,
                        suggestions: currentResumeData.suggestions
                    })
                });
                
                if (!response.ok) {
                    const errorData = await response.json().catch(() => ({ detail: `Server error: ${response.status}` }));
                    throw new Error(errorData.detail || `Server error: ${response.status}`);
                }
                
                // Get PDF blob
                const blob = await response.blob();
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'improved_resume.pdf';
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
                
                showStatus('Improved resume (PDF) downloaded!', 'success');
            } catch (error) {
                showStatus(`Error generating PDF: ${error.message}`, 'error');
                console.error('PDF generation error:', error);
            } finally {
                downloadPdfBtn.disabled = false;
                downloadPdfBtn.textContent = '📄 PDF';
            }
        });
    }
}

// Check server on popup open
checkServer();

