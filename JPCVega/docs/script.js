// Function to extract text content from YAML language structure
function getLocalizedContent(content) {
    if (!content) return '';
    if (typeof content === 'string') return content;
    
    // Prefer English (en_us), fallback to first available language
    if (content.en_us) return content.en_us;
    
    // If no en_us, take the first available language value
    for (let lang in content) {
        if (content[lang]) return content[lang];
    }
    return '';
}

// Function to create a tree item
function createTreeItem(item) {
    const li = document.createElement('li');
    const itemContent = document.createElement('div');
    itemContent.className = 'item-content';

    // Add icon if present
    if (item.icon) {
        const icon = document.createElement('img');
        icon.src = item.icon;
        icon.className = 'icon';
        itemContent.appendChild(icon);
    }

    // Create title span with language support
    const title = document.createElement('div');
    title.className = 'title';
    if (typeof item.title === 'object') {
        for (let lang in item.title) {
            const titleSpan = document.createElement('span');
            titleSpan.setAttribute('data-lang', lang);
            titleSpan.textContent = item.title[lang] || '';
            title.appendChild(titleSpan);
        }
    } else {
        title.textContent = item.title || '';
    }
    itemContent.appendChild(title);

    // Create description with language support
    if (item.tooltip || item.description) {
        const desc = document.createElement('div');
        desc.className = 'description';
        const content = item.tooltip || item.description;
        
        if (typeof content === 'object') {
            for (let lang in content) {
                const descSpan = document.createElement('span');
                descSpan.setAttribute('data-lang', lang);
                descSpan.textContent = content[lang] || '';
                desc.appendChild(descSpan);
            }
        } else {
            desc.textContent = content;
        }
        itemContent.appendChild(desc);
    }

    li.appendChild(itemContent);

    // Add appropriate classes
    li.className = `item-${item.type || 'default'}`;
    if (item.children && item.children.length > 0) {
        li.classList.add('has-children');
        const ul = document.createElement('ul');
        item.children.forEach(child => {
            ul.appendChild(createTreeItem(child));
        });
        li.appendChild(ul);
    }

    // Add click handler for expansion
    li.addEventListener('click', function(e) {
        e.stopPropagation();
        if (this.classList.contains('has-children')) {
            this.classList.toggle('expanded');
        }
    });

    return li;
}

// Initialize tree when document is ready
document.addEventListener('DOMContentLoaded', function() {
    fetch('tree-data.json')
        .then(response => response.json())
        .then(data => {
            const tree = document.querySelector('.tree');
            data.forEach(item => {
                tree.appendChild(createTreeItem(item));
            });
        })
        .catch(error => console.error('Error loading tree data:', error));
});