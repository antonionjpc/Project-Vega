// Script to handle UI for pyRevit extensions documentation

document.addEventListener('DOMContentLoaded', function() {
    // DOM elements
    const packageNav = document.getElementById('package-nav');
    const tabFlyout = document.getElementById('tab-flyout');
    const panelFlyout = document.getElementById('panel-flyout');
    const cardsDisplay = document.getElementById('cards-display');
    
    // State
    let treeData = [];
    let activePackage = null;
    let activeTab = null;
    let activePanel = null;
    
    // Load data from embedded JSON instead of fetch
    try {
        const jsonElement = document.getElementById('tree-data');
        if (!jsonElement) {
            console.error('JSON data container not found');
            packageNav.innerHTML = '<div class="empty-message">Error loading extension data</div>';
            return;
        }
        
        const jsonText = jsonElement.textContent.trim();
        if (!jsonText) {
            console.error('JSON data is empty');
            packageNav.innerHTML = '<div class="empty-message">No extension data available</div>';
            return;
        }
        
        treeData = JSON.parse(jsonText);
        console.log('Data loaded successfully:', treeData);
        buildPackageNavigation();
    } catch (error) {
        console.error('Error loading data:', error);
        packageNav.innerHTML = '<div class="empty-message">Error loading extension data</div>';
    }
    
    // Build package navigation - enhanced for smoother transitions
    function buildPackageNavigation() {
        packageNav.innerHTML = '';
        
        if (!treeData || treeData.length === 0) {
            packageNav.innerHTML = '<div class="empty-message">No packages available</div>';
            return;
        }
        
        treeData.forEach((pkg, index) => {
            const button = document.createElement('button');
            button.className = 'package-button';
            button.textContent = pkg.title || `Package ${index + 1}`;
            button.dataset.index = index;
            
            button.addEventListener('click', function() {
                // Much improved transition behavior - slower and more natural
                const clickedIndex = parseInt(this.dataset.index);
                const allButtons = document.querySelectorAll('.package-button');
                
                // If clicking the already active button, do nothing
                if (this.classList.contains('active')) {
                    return;
                }
                
                // Remove active class from all buttons with a small delay for natural transition
                allButtons.forEach(btn => {
                    btn.classList.remove('active');
                });
                
                // Use a longer delay to allow the removal transition to start
                setTimeout(() => {
                    // Add active class to clicked button
                    this.classList.add('active');
                    
                    // Update state
                    activePackage = clickedIndex;
                    activeTab = null;
                    activePanel = null;
                    
                    // Build content with slight delay for smoother visual flow
                    setTimeout(() => {
                        buildTabFlyout(activePackage);
                        resetPanelAndCards();
                    }, 100);
                }, 200); // Longer delay for much more natural transition timing
            });
            
            packageNav.appendChild(button);
        });
        
        // Activate first package by default with enhanced timing
        if (treeData.length > 0) {
            setTimeout(() => {
                const firstButton = packageNav.querySelector('.package-button');
                if (firstButton) firstButton.click();
            }, 100); // Small delay for smoother initial load
        }
    }

    // Build tab navigation - remove height update calls
    function buildTabFlyout(packageIndex) {
        fadeElement(tabFlyout, () => {
            tabFlyout.innerHTML = '';
            
            const pkg = treeData[packageIndex];
            if (!pkg || !pkg.children) {
                tabFlyout.innerHTML = '<div class="empty-message">No tabs available</div>';
                return;
            }
            
            // Handle cases where children is an object rather than an array
            const processChildren = (child) => {
                if (Array.isArray(child)) return child;
                if (child && typeof child === 'object' && child.type) {
                    // If a single child object with its own hierarchy, return as single-item array
                    return [child];
                }
                return [];
            };
            
            const tabs = processChildren(pkg.children).filter(item => 
                item.type && (item.type.toLowerCase() === 'tab' || 
                item.type.toLowerCase().endsWith('.tab'))
            );
            
            if (tabs.length === 0) {
                tabFlyout.innerHTML = `<div class="empty-message">
                    No tabs found in ${pkg.title}. Available types: 
                    ${typeof pkg.children === 'object' && pkg.children.type ? pkg.children.type : 'Unknown'}
                </div>`;
                return;
            }
            
            tabs.forEach((tab, index) => {
                const button = document.createElement('button');
                button.className = 'tab-button';
                button.textContent = tab.title || `Tab ${index + 1}`;
                button.dataset.index = index;
                
                button.addEventListener('click', function() {
                    document.querySelectorAll('.tab-button').forEach(btn => btn.classList.remove('active'));
                    this.classList.add('active');
                    
                    activeTab = parseInt(this.dataset.index);
                    activePanel = null;
                    
                    buildPanelFlyout(packageIndex, activeTab);
                    resetCards();
                });
                
                tabFlyout.appendChild(button);
            });
            
            // Activate first tab by default
            if (tabs.length > 0) {
                const firstButton = tabFlyout.querySelector('.tab-button');
                if (firstButton) firstButton.click();
            }
            
            // Remove height update call - no longer needed
        });
    }

    // Build panel navigation - update for horizontal layout below tabs
    function buildPanelFlyout(packageIndex, tabIndex) {
        fadeElement(panelFlyout, () => {
            panelFlyout.innerHTML = '';
            
            const pkg = treeData[packageIndex];
            if (!pkg) return;
            
            // Handle object vs array children
            const processChildren = (child) => {
                if (Array.isArray(child)) return child;
                if (child && typeof child === 'object' && child.type) {
                    return [child];
                }
                return [];
            };
            
            const tabs = processChildren(pkg.children).filter(item => 
                item.type && (item.type.toLowerCase() === 'tab' || 
                item.type.toLowerCase().endsWith('.tab'))
            );
            
            if (tabIndex >= tabs.length) return;
            
            const tab = tabs[tabIndex];
            if (!tab) return;
            
            // Enhanced handling for both array and object children
            let panels = [];
            if (tab.children) {
                if (Array.isArray(tab.children)) {
                    // Standard case: children is an array
                    panels = tab.children.filter(item => 
                        item.type && (item.type.toLowerCase() === 'panel' || 
                        item.type.toLowerCase().endsWith('.panel'))
                    );
                } else if (typeof tab.children === 'object' && tab.children.type) {
                    // Special case: children is a single object (like Config panel)
                    if (tab.children.type.toLowerCase() === 'panel' || 
                        tab.children.type.toLowerCase().endsWith('.panel')) {
                        panels = [tab.children];
                    }
                }
            }
            
            if (panels.length === 0) {
                panelFlyout.innerHTML = `<div class="empty-message">
                    No panels found in ${tab.title}
                </div>`;
                return;
            }
            
            panels.forEach((panel, index) => {
                const button = document.createElement('button');
                button.className = 'panel-button';
                button.textContent = panel.title || `Panel ${index + 1}`;
                button.dataset.index = index;
                
                button.addEventListener('click', function() {
                    document.querySelectorAll('.panel-button').forEach(btn => btn.classList.remove('active'));
                    this.classList.add('active');
                    
                    activePanel = parseInt(this.dataset.index);
                    buildCardsDisplay(packageIndex, tabIndex, activePanel);
                });
                
                panelFlyout.appendChild(button);
            });
            
            // Activate first panel by default
            if (panels.length > 0) {
                const firstButton = panelFlyout.querySelector('.panel-button');
                if (firstButton) firstButton.click();
            }
        });
    }
    
    // Build cards display - simplified to prevent overlapping issues
    function buildCardsDisplay(packageIndex, tabIndex, panelIndex) {
        // Clear immediately to prevent flicker
        cardsDisplay.innerHTML = '';
        cardsDisplay.style.opacity = '0.5';
        
        try {
            const pkg = treeData[packageIndex];
            if (!pkg) {
                cardsDisplay.innerHTML = '<div class="empty-message">Package not found</div>';
                cardsDisplay.style.opacity = '1';
                return;
            }
            
            // Handle children structure more robustly
            const getChildrenArray = (obj) => {
                if (!obj) return [];
                if (Array.isArray(obj)) return obj;
                if (obj.children) return getChildrenArray(obj.children);
                if (obj.type) return [obj]; // Single object
                return [];
            };
            
            const tabs = getChildrenArray(pkg.children).filter(item => 
                item && item.type && item.type.toLowerCase().includes('tab')
            );
            
            if (tabIndex >= tabs.length || !tabs[tabIndex]) {
                cardsDisplay.innerHTML = '<div class="empty-message">Tab not found</div>';
                cardsDisplay.style.opacity = '1';
                return;
            }
            
            const tab = tabs[tabIndex];
            
            // Enhanced panel handling to match the buildPanelFlyout logic
            let panels = [];
            if (tab.children) {
                if (Array.isArray(tab.children)) {
                    panels = tab.children.filter(item => 
                        item && item.type && item.type.toLowerCase().includes('panel')
                    );
                } else if (typeof tab.children === 'object' && tab.children.type) {
                    if (tab.children.type.toLowerCase().includes('panel')) {
                        panels = [tab.children];
                    }
                }
            }
            
            if (panelIndex >= panels.length || !panels[panelIndex]) {
                cardsDisplay.innerHTML = '<div class="empty-message">Panel not found</div>';
                cardsDisplay.style.opacity = '1';
                return;
            }
            
            const panel = panels[panelIndex];
            let items = getChildrenArray(panel.children);
            
            // Filter items for English content only
            items = filterEnglishItems(items);
            
            if (items.length === 0) {
                cardsDisplay.innerHTML = '<div class="empty-message">No English items in this panel</div>';
                cardsDisplay.style.opacity = '1';
                return;
            }
            
            console.log(`Building ${items.length} English-only cards for panel: ${panel.title}`);
            
            // Create cards synchronously to prevent layout issues
            items.forEach((item, index) => {
                try {
                    const card = createItemCard(item);
                    if (card) {
                        cardsDisplay.appendChild(card);
                    }
                } catch (error) {
                    console.error(`Error creating card ${index}:`, error);
                }
            });
            
            // Restore opacity
            cardsDisplay.style.opacity = '1';
            
        } catch (error) {
            console.error('Error building cards display:', error);
            cardsDisplay.innerHTML = '<div class="empty-message">Error loading items</div>';
            cardsDisplay.style.opacity = '1';
        }
    }
    
    // Enhanced fade with staggered timing for better visual flow
    function fadeElement(element, callback) {
        element.style.transition = 'opacity 0.3s ease-out';
        element.style.opacity = 0;
        setTimeout(() => {
            callback();
            element.style.opacity = 1;
        }, 150); // Slightly longer fade for smoother transition
    }
    
    function resetPanelAndCards() {
        panelFlyout.innerHTML = '<div class="empty-message">Select a tab to view panels</div>';
        cardsDisplay.innerHTML = '<div class="empty-message">Select a panel to view items</div>';
    }
    
    function resetCards() {
        cardsDisplay.innerHTML = '<div class="empty-message">Select a panel to view items</div>';
    }
    
    // Helper function to check if text is English-only
    function isEnglishText(text) {
        if (!text || typeof text !== 'string') return false;
        
        // Filter out entries that start with language prefixes
        const languagePrefixes = ['ru:', 'de:', 'fr:', 'es:', 'it:', 'pt:', 'zh:', 'ja:', 'ko:'];
        const lowerText = text.toLowerCase().trim();
        
        // Check if starts with any language prefix
        if (languagePrefixes.some(prefix => lowerText.startsWith(prefix))) {
            return false;
        }
        
        // Filter out entries that are just punctuation or empty
        if (lowerText === '|-' || lowerText === '>-' || lowerText === '' || lowerText === '-') {
            return false;
        }
        
        return true;
    }

    // Helper function to filter out non-English items
    function filterEnglishItems(items) {
        if (!Array.isArray(items)) return items;
        
        return items.filter(item => {
            if (!item || typeof item !== 'object') return false;
            
            // Check title for English content
            if (!isEnglishText(item.title)) return false;
            
            // Recursively filter children
            if (item.children && Array.isArray(item.children)) {
                item.children = filterEnglishItems(item.children);
                // Keep item even if no children remain (might be a container)
            }
            
            return true;
        });
    }

    // Enhanced card creation with English-only filtering
    function createItemCard(item) {
        if (!item || !item.type) {
            console.warn('Invalid item:', item);
            return null;
        }
        
        // Filter out non-English titles
        if (!isEnglishText(item.title)) {
            console.log(`Filtered out non-English item: ${item.title}`);
            return null;
        }
        
        // Filter out items without a valid type
        const validTypes = ['pushbutton', 'smartbutton', 'pulldown', 'stack', 'splitbutton', 'togglebutton'];
        if (!item.type || !validTypes.includes(item.type.toLowerCase())) {
            console.log(`Filtered out item with invalid type: ${item.title} (${item.type})`);
            return null;
        }
        
        const card = document.createElement('div');
        card.className = 'item-card';
        card.dataset.type = item.type;
        
        // Add type-specific class
        const typeClass = item.type.toLowerCase().replace(/[^\w-]/g, '');
        card.classList.add(`${typeClass}-card`);
        
        // Create header with icon and title
        const cardHeader = document.createElement('div');
        cardHeader.className = 'card-header';
        
        // Add icon with proper error handling
        if (item.icon && item.icon.trim()) {
            const iconImg = document.createElement('img');
            iconImg.className = 'card-icon';
            iconImg.src = item.icon;
            iconImg.alt = `${item.title || 'Item'} icon`;
            iconImg.style.width = '48px';
            iconImg.style.height = '48px';
            iconImg.style.objectFit = 'contain';
            iconImg.style.flexShrink = '0';
            
            iconImg.onerror = function() {
                this.style.display = 'none';
                console.warn(`Icon failed to load: ${item.icon}`);
            };
            
            cardHeader.appendChild(iconImg);
        }
        
        // Add title
        const titleEl = document.createElement('h3');
        titleEl.className = 'card-title';
        titleEl.textContent = item.title || 'Untitled';
        
        // Add type badge
        const typeBadge = document.createElement('span');
        typeBadge.className = 'item-type';
        typeBadge.textContent = item.type;
        titleEl.appendChild(typeBadge);
        
        cardHeader.appendChild(titleEl);
        card.appendChild(cardHeader);
        
        // Add description with forced visibility
        const descEl = document.createElement('div');
        descEl.className = 'card-description';
        
        if (item.description && item.description.trim()) {
            descEl.innerHTML = item.description.replace(/\n/g, '<br>');
            console.log(`Added description for ${item.title}`);
        } else {
            descEl.innerHTML = '<em>No description available.</em>';
            descEl.classList.add('placeholder-description');
        }
        
        card.appendChild(descEl);
        
        // Add children with expandable functionality and English filtering
        if (item.children && Array.isArray(item.children) && item.children.length > 0) {
            // Filter children for English content only
            const englishChildren = filterEnglishItems(item.children);
            
            if (englishChildren.length > 0) {
                const childrenContainer = document.createElement('div');
                childrenContainer.className = 'card-children';
                
                // Create expandable child items
                englishChildren.forEach((child, index) => {
                    const childItem = createChildItem(child, index);
                    if (childItem) {
                        childrenContainer.appendChild(childItem);
                    }
                });
                
                // Only add container if it has children
                if (childrenContainer.children.length > 0) {
                    card.appendChild(childrenContainer);
                }
            }
        }
        
        return card;
    }
    
    // Create individual expandable child item with English filtering
    function createChildItem(child, index) {
        // Filter out non-English titles
        if (!isEnglishText(child.title)) {
            console.log(`Filtered out non-English child: ${child.title}`);
            return null;
        }
        
        const childItem = document.createElement('div');
        childItem.className = 'child-item';
        childItem.dataset.childIndex = index;
        
        // Check if child has expandable content (description or nested children)
        const hasExpandableContent = (child.description && child.description.trim() && isEnglishText(child.description)) || 
                                    (child.children && child.children.length > 0);
        
        if (hasExpandableContent) {
            childItem.classList.add('expandable');
        }
        
        // Add icon if available
        if (child.icon && child.icon.trim()) {
            const iconImg = document.createElement('img');
            iconImg.className = 'child-detail-icon';
            iconImg.src = child.icon;
            iconImg.alt = `${child.title} icon`;
            iconImg.style.width = '24px';
            iconImg.style.height = '24px';
            iconImg.style.objectFit = 'contain';
            iconImg.style.flexShrink = '0';
            
            iconImg.onerror = function() {
                this.style.display = 'none';
                console.warn(`Child icon failed to load: ${child.icon}`);
            };
            
            childItem.appendChild(iconImg);
        }
        
        // Create child item content with detailed info
        const titleSpan = document.createElement('span');
        titleSpan.className = 'child-title';
        titleSpan.textContent = child.title || 'Untitled';
        
        const typeIndicator = document.createElement('span');
        typeIndicator.className = 'child-detail-type';
        typeIndicator.textContent = child.type;
        
        childItem.appendChild(titleSpan);
        childItem.appendChild(typeIndicator);
        
        // Add expansion indicator if expandable
        if (hasExpandableContent) {
            const expandIndicator = document.createElement('span');
            expandIndicator.className = 'child-expand-indicator';
            expandIndicator.textContent = '▼';
            childItem.appendChild(expandIndicator);
            
            // Add click handler for expansion
            childItem.addEventListener('click', function(e) {
                e.stopPropagation();
                toggleChildExpansion(this, child);
            });
        }
        
        return childItem;
    }
    
    // Toggle child item expansion
    function toggleChildExpansion(childElement, childData) {
        const isExpanded = childElement.classList.contains('expanded');
        
        // Close any other expanded children in the same container
        const container = childElement.closest('.card-children');
        const otherExpanded = container.querySelectorAll('.child-item.expanded');
        otherExpanded.forEach(item => {
            if (item !== childElement) {
                collapseChildItem(item);
            }
        });
        
        if (isExpanded) {
            collapseChildItem(childElement);
        } else {
            expandChildItem(childElement, childData);
        }
    }
    
    // Expand child item with details
    function expandChildItem(childElement, childData) {
        childElement.classList.add('expanded');
        
        // Create or show details panel
        let detailsPanel = childElement.nextElementSibling;
        if (!detailsPanel || !detailsPanel.classList.contains('child-expanded-details')) {
            detailsPanel = createChildDetailsPanel(childData);
            childElement.insertAdjacentElement('afterend', detailsPanel);
        }
        
        // Animate expansion
        detailsPanel.classList.remove('hide');
        detailsPanel.classList.add('show');
        
        console.log(`Expanded child: ${childData.title}`);
    }
    
    // Collapse child item
    function collapseChildItem(childElement) {
        childElement.classList.remove('expanded');
        
        const detailsPanel = childElement.nextElementSibling;
        if (detailsPanel && detailsPanel.classList.contains('child-expanded-details')) {
            detailsPanel.classList.remove('show');
            detailsPanel.classList.add('hide');
            
            // Remove after animation
            setTimeout(() => {
                if (detailsPanel.parentNode) {
                    detailsPanel.parentNode.removeChild(detailsPanel);
                }
            }, 300);
        }
    }
    
    // Create detailed panel for child item
    function createChildDetailsPanel(childData) {
        const panel = document.createElement('div');
        panel.className = 'child-expanded-details';
        
        const content = document.createElement('div');
        content.className = 'child-detail-content';
        
        // Description - only show if English
        const description = document.createElement('div');
        description.className = 'child-detail-description';
        
        if (childData.description && childData.description.trim() && isEnglishText(childData.description)) {
            description.innerHTML = childData.description.replace(/\n/g, '<br>');
        } else {
            description.textContent = 'No English description available.';
            description.classList.add('empty');
        }
        
        content.appendChild(description);
        
        // Nested children if any - filter for English
        if (childData.children && childData.children.length > 0) {
            const englishChildren = filterEnglishItems(childData.children);
            
            if (englishChildren.length > 0) {
                const nestedContainer = document.createElement('div');
                nestedContainer.className = 'child-nested-items';
                
                const nestedHeader = document.createElement('div');
                nestedHeader.className = 'child-nested-header';
                nestedHeader.textContent = `Nested Items (${englishChildren.length})`;
                nestedContainer.appendChild(nestedHeader);
                
                // Show up to 3 nested items
                englishChildren.slice(0, 3).forEach(nestedChild => {
                    if (!nestedChild || !nestedChild.type) return;
                    
                    const nestedItem = document.createElement('div');
                    nestedItem.className = 'child-nested-item';
                    
                    const nestedType = document.createElement('span');
                    nestedType.className = 'child-nested-type';
                    nestedType.textContent = getTypeShortName(nestedChild.type);
                    
                    const nestedTitle = document.createElement('span');
                    nestedTitle.textContent = nestedChild.title || 'Untitled';
                    
                    nestedItem.appendChild(nestedType);
                    nestedItem.appendChild(nestedTitle);
                    nestedContainer.appendChild(nestedItem);
                });
                
                if (englishChildren.length > 3) {
                    const moreIndicator = document.createElement('div');
                    moreIndicator.className = 'child-nested-item';
                    moreIndicator.innerHTML = `<em>... and ${englishChildren.length - 3} more items</em>`;
                    moreIndicator.style.fontStyle = 'italic';
                    moreIndicator.style.opacity = '0.7';
                    nestedContainer.appendChild(moreIndicator);
                }
                
                content.appendChild(nestedContainer);
            }
        }
        
        panel.appendChild(content);
        return panel;
    }

    // Helper function to get short name for type indicators
    function getTypeShortName(type) {
        const typeMap = {
            'pushbutton': 'BTN',
            'smartbutton': 'SMART',
            'pulldown': 'MENU',
            'stack': 'STACK',
            'splitbutton': 'SPLIT',
            'splitpushbutton': 'SPLIT',
            'togglebutton': 'TOGGLE'
        };
        
        // Extract the base type without .extension
        const baseType = type.toLowerCase().replace(/\..+$/, '');
        
        // Return the mapped type or first 3 characters if not found
        return typeMap[baseType] || baseType.substring(0, 3).toUpperCase();
    }
});