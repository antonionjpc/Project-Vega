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
        
        // Debug Override structure
        if (treeData && treeData.tabs) {
            const vegaTab = treeData.tabs.find(tab => tab.title === 'Vega');
            if (vegaTab) {
                const modifyPanel = vegaTab.children.find(panel => panel.title === 'Modify');
                if (modifyPanel) {
                    const overrideStack = modifyPanel.children.find(item => item.title === 'Override');
                    if (overrideStack) {
                        console.log('=== OVERRIDE STRUCTURE DEBUG ===');
                        console.log(`Override stack found with ${overrideStack.children?.length || 0} children`);
                        overrideStack.children?.forEach((child, idx) => {
                            console.log(`  Child ${idx}: "${child.title}" (${child.type}) - ${child.children?.length || 0} nested children`);
                            if (child.children && child.children.length > 0) {
                                child.children.forEach((nested, nestedIdx) => {
                                    console.log(`    Nested ${nestedIdx}: "${nested.title}" (${nested.type})`);
                                });
                            }
                        });
                    }
                }
            }
        }
        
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
            
            // Add focus management for dimming effect
            setupCardFocusManagement();
            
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
        const validTypes = ['pushbutton', 'smartbutton', 'pulldown', 'stack', 'splitbutton', 'splitpushbutton', 'togglebutton'];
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
            
            console.log(`Processing children for ${item.title}: ${item.children.length} total, ${englishChildren.length} English`);
            
            // Only proceed if we have valid English children
            if (englishChildren.length > 0) {
                const childrenContainer = document.createElement('div');
                childrenContainer.className = 'card-children';
                
                // Create expandable child items directly without header
                let actualChildrenCreated = 0;
                englishChildren.forEach((child, index) => {
                    console.log(`Creating child item: ${child.title} (${child.type})`);
                    const childItem = createChildItem(child, index);
                    if (childItem) {
                        childrenContainer.appendChild(childItem);
                        actualChildrenCreated++;
                    } else {
                        console.warn(`Failed to create child item for: ${child.title}`);
                    }
                });
                
                // Only add container if we actually created child items
                if (actualChildrenCreated > 0) {
                    card.appendChild(childrenContainer);
                    console.log(`Added children container with ${actualChildrenCreated} items for ${item.title}`);
                } else {
                    console.warn(`No child items were successfully created for ${item.title}`);
                }
            } else {
                console.log(`No English children found for ${item.title}`);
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
        
        console.log(`Creating child item: ${child.title} (${child.type})`);
        
        const childItem = document.createElement('div');
        childItem.className = 'child-item';
        childItem.dataset.childIndex = index;
        
        // Check if child has expandable content (description or nested children)
        // Enhanced to ensure proper detection of expandable Override items and pushbuttons with descriptions
        let hasExpandableContent = false;
        
        // Check for description - pushbuttons with descriptions should be expandable
        if (child.description && child.description.trim() && isEnglishText(child.description)) {
            hasExpandableContent = true;
            console.log(`Item "${child.title}" marked expandable due to description`);
        }
        
        // Check for children - with special handling for Override items
        if (child.children && Array.isArray(child.children) && child.children.length > 0) {
            // For Override-related items, be more lenient about expandable detection
            if (child.title && child.title.toLowerCase().includes('override')) {
                hasExpandableContent = true;
                console.log(`Override item "${child.title}" marked as expandable (${child.children.length} children)`);
            } else {
                // For non-Override items, filter children first to ensure there are English children
                const englishChildren = filterEnglishItems(child.children);
                if (englishChildren && englishChildren.length > 0) {
                    hasExpandableContent = true;
                }
            }
        }
        
        if (hasExpandableContent) {
            childItem.classList.add('expandable');
            console.log(`Child ${child.title} is expandable`);
        } else {
            console.log(`Child ${child.title} is NOT expandable - no description or children`);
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
            
            iconImg.onload = function() {
                console.log(`Child icon loaded successfully: ${child.title}`);
            };
            
            childItem.appendChild(iconImg);
        } else {
            console.log(`No icon for child: ${child.title}`);
        }
        
        // Create child item content with detailed info
        const titleSpan = document.createElement('span');
        titleSpan.className = 'child-title';
        titleSpan.textContent = child.title || 'Untitled';
        titleSpan.style.color = 'var(--color-text)';
        titleSpan.style.fontWeight = 'var(--font-regular)';
        
        const typeIndicator = document.createElement('span');
        typeIndicator.className = 'child-detail-type';
        typeIndicator.textContent = child.type;
        typeIndicator.style.color = 'var(--color-text-secondary)';
        typeIndicator.style.fontSize = '11px';
        typeIndicator.style.textTransform = 'uppercase';
        typeIndicator.style.marginLeft = 'auto';
        
        childItem.appendChild(titleSpan);
        childItem.appendChild(typeIndicator);
        
        // Add expansion indicator if expandable
        if (hasExpandableContent) {
            const expandIndicator = document.createElement('span');
            expandIndicator.className = 'child-expand-indicator';
            expandIndicator.textContent = '▼';
            expandIndicator.style.marginLeft = '8px';
            expandIndicator.style.fontSize = '12px';
            expandIndicator.style.color = 'var(--color-accent)';
            expandIndicator.style.transition = 'all 0.2s ease';
            childItem.appendChild(expandIndicator);
            
            // Add click handler for expansion
            childItem.addEventListener('click', function(e) {
                e.stopPropagation();
                console.log(`CLICK EVENT: ${child.title} (${child.type}) - children: ${child.children?.length || 0}`);
                
                // Special debug for Override items
                if (child.title && child.title.toLowerCase().includes('override')) {
                    console.log(`OVERRIDE CLICK: Attempting to expand "${child.title}"`);
                    if (child.children && child.children.length > 0) {
                        console.log(`Override has ${child.children.length} children to show`);
                        child.children.forEach((c, idx) => console.log(`  ${idx}: ${c.title} (${c.type})`));
                    }
                }
                
                toggleChildExpansion(this, child);
            });
        }
        
        console.log(`Successfully created child item: ${child.title}`);
        return childItem;
    }
    
    // Auto-scroll function to ensure expanded content is fully visible
    function scrollToEnsureVisible(childElement, detailsPanel) {
        const viewport = window;
        const viewportHeight = viewport.innerHeight;
        const viewportTop = viewport.pageYOffset || document.documentElement.scrollTop;
        
        console.log(`=== AUTO-SCROLL DEBUG ===`);
        console.log(`Viewport height: ${viewportHeight}`);
        console.log(`Current scroll position: ${viewportTop}`);
        
        // Get the bounds of the expanded content
        const childRect = childElement.getBoundingClientRect();
        const panelRect = detailsPanel.getBoundingClientRect();
        
        // Calculate the total expanded area
        const expandedTop = childRect.top + viewportTop;
        const expandedBottom = panelRect.bottom + viewportTop;
        const expandedHeight = expandedBottom - expandedTop;
        
        console.log(`Child element top: ${childRect.top} (absolute: ${expandedTop})`);
        console.log(`Panel bottom: ${panelRect.bottom} (absolute: ${expandedBottom})`);
        console.log(`Total expanded height: ${expandedHeight}`);
        
        // Always scroll to position expanded content in the upper portion for better visibility
        // This is more aggressive than before - we want the content clearly visible
        const targetScrollTop = expandedTop - (viewportHeight * 0.1); // 10% from top
        
        console.log(`Target scroll position: ${targetScrollTop}`);
        
        // Always scroll - don't check if it's "optimally positioned" as this was too conservative
        viewport.scrollTo({
            top: Math.max(0, targetScrollTop), // Don't scroll above page top
            behavior: 'smooth'
        });
        
        const childTitle = childElement.querySelector('.child-title')?.textContent || 'Unknown item';
        console.log(`Auto-scrolled to position "${childTitle}" content at top of viewport`);
        console.log(`=== END AUTO-SCROLL DEBUG ===`);
    }

    // Auto-scroll function to ensure a main card is fully visible
    function scrollToEnsureCardVisible(cardElement) {
        const viewport = window;
        const viewportHeight = viewport.innerHeight;
        const viewportTop = viewport.pageYOffset || document.documentElement.scrollTop;
        
        // Get the bounds of the card
        const cardRect = cardElement.getBoundingClientRect();
        const cardTop = cardRect.top + viewportTop;
        const cardHeight = cardRect.height;
        
        // Always scroll to position card in upper portion for optimal viewing
        // More aggressive positioning - always scroll to bring card to top area
        const targetScrollTop = cardTop - (viewportHeight * 0.15); // 15% from top
        
        // Always scroll - don't check positioning conditions
        viewport.scrollTo({
            top: Math.max(0, targetScrollTop), // Don't scroll above page top
            behavior: 'smooth'
        });
        
        const cardTitle = cardElement.querySelector('.card-title')?.textContent || 'Unknown card';
        console.log(`Auto-scrolled to position "${cardTitle}" card optimally in viewport`);
    }

    // Toggle child item expansion with nested accordion behavior
    function toggleChildExpansion(childElement, childData) {
        const isExpanded = childElement.classList.contains('expanded');
        
        // Find all currently expanded items
        const allExpanded = document.querySelectorAll('.child-item.expanded');
        
        // Only close items that are not nested within each other
        allExpanded.forEach(item => {
            if (item !== childElement) {
                // Check if the clicked item is nested inside this expanded item
                const clickedIsNested = item.nextElementSibling && 
                                       item.nextElementSibling.contains && 
                                       item.nextElementSibling.contains(childElement);
                
                // Check if this item is nested inside the clicked item's expansion area
                const thisIsNested = childElement.nextElementSibling && 
                                    childElement.nextElementSibling.contains && 
                                    childElement.nextElementSibling.contains(item);
                
                // Only collapse if they're not in a nested relationship
                if (!clickedIsNested && !thisIsNested) {
                    collapseChildItem(item);
                }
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
        
        // Auto-scroll to ensure expanded content is visible
        setTimeout(() => {
            scrollToEnsureVisible(childElement, detailsPanel);
        }, 300); // Wait for expansion animation to complete
        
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
        
        // Nested children if any - filter for English with special handling for Override items
        if (childData.children && childData.children.length > 0) {
            let englishChildren;
            
            // Special handling for Override items - be more permissive
            if (childData.title && childData.title.toLowerCase().includes('override')) {
                console.log(`Processing Override item "${childData.title}" with ${childData.children.length} children`);
                // For Override items, include all children (they should be English anyway)
                englishChildren = childData.children.filter(child => 
                    child && child.title && child.type
                );
            } else {
                englishChildren = filterEnglishItems(childData.children);
            }
            
            if (englishChildren.length > 0) {
                const nestedContainer = document.createElement('div');
                nestedContainer.className = 'child-nested-items';
                
                // Create nested child items directly without header
                let actualNestedCreated = 0;
                englishChildren.forEach((nestedChild, index) => {
                    if (!nestedChild || !nestedChild.type) return;
                    
                    console.log(`Creating nested child card: ${nestedChild.title} (${nestedChild.type})`);
                    const nestedCard = createChildItem(nestedChild, index);
                    if (nestedCard) {
                        nestedContainer.appendChild(nestedCard);
                        actualNestedCreated++;
                    } else {
                        console.warn(`Failed to create nested child card for: ${nestedChild.title}`);
                    }
                });
                
                // Only add container if we actually created nested items
                if (actualNestedCreated > 0) {
                    content.appendChild(nestedContainer);
                    console.log(`Added nested container with ${actualNestedCreated} items for ${childData.title}`);
                } else {
                    console.warn(`No nested items were successfully created for ${childData.title}`);
                }
            } else {
                console.log(`No valid English children found for ${childData.title}`);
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
    
    // Setup focus management for card dimming effect
    function setupCardFocusManagement() {
        const cards = document.querySelectorAll('.item-card');
        const cardsContainer = document.getElementById('cards-display');
        
        if (!cards.length || !cardsContainer) return;
        
        // Remove any existing focus states
        cardsContainer.classList.remove('has-focus');
        cards.forEach(card => card.classList.remove('card-focused'));
        
        cards.forEach(card => {
            // Add mouseenter event for fast focus
            card.addEventListener('mouseenter', function() {
                // Clear any existing focused card
                cards.forEach(c => c.classList.remove('card-focused'));
                
                // Set this card as focused
                this.classList.add('card-focused');
                cardsContainer.classList.add('has-focus');
            });
        });
        
        // Add mouseleave for the entire cards container to clear focus
        cardsContainer.addEventListener('mouseleave', function() {
            cards.forEach(card => card.classList.remove('card-focused'));
            this.classList.remove('has-focus');
        });
        
        // Handle child item interactions to maintain card focus
        document.addEventListener('click', function(event) {
            const clickedCard = event.target.closest('.item-card');
            if (clickedCard) {
                // Clear any existing focused card
                cards.forEach(c => c.classList.remove('card-focused'));
                
                // Set clicked card as focused
                clickedCard.classList.add('card-focused');
                cardsContainer.classList.add('has-focus');
                
                // Auto-scroll to ensure the clicked card is fully visible
                setTimeout(() => {
                    scrollToEnsureCardVisible(clickedCard);
                }, 50); // Reduced delay for more responsive scrolling
            }
        });
    }
});