// Content script - runs on web pages
// Can be used to extract job descriptions from common job sites

console.log('Resume Matcher extension loaded');

// Listen for messages from popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'extractJobDescription') {
        const jobDescription = extractJobDescriptionFromPage();
        sendResponse({ success: true, text: jobDescription });
    }
    return true;
});

function extractJobDescriptionFromPage() {
    // Common job board selectors
    const selectors = [
        '[class*="job-description"]',
        '[class*="jobDescription"]',
        '[id*="job-description"]',
        '[id*="jobDescription"]',
        '[class*="description"]',
        'article',
        'main',
        '.content'
    ];
    
    for (const selector of selectors) {
        const element = document.querySelector(selector);
        if (element) {
            const text = element.innerText || element.textContent;
            if (text && text.length > 100) {
                return text.trim();
            }
        }
    }
    
    return document.body.innerText || '';
}

