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
    let autoScrollInProgress = false;
    let autoScrollTimeoutId = null;
    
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
                // Override delayed dimming on new click
                if (autoScrollTimeoutId) {
                    clearTimeout(autoScrollTimeoutId);
                    autoScrollInProgress = false;
                    console.log(`New package click - override delayed dimming`);
                }
                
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
                    // Override delayed dimming on new click
                    if (autoScrollTimeoutId) {
                        clearTimeout(autoScrollTimeoutId);
                        autoScrollInProgress = false;
                        console.log(`New tab click - override delayed dimming`);
                    }
                    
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
                    // Override delayed dimming on new click
                    if (autoScrollTimeoutId) {
                        clearTimeout(autoScrollTimeoutId);
                        autoScrollInProgress = false;
                        console.log(`New panel click - override delayed dimming`);
                    }
                    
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
                
                // Override delayed dimming on new click
                if (autoScrollTimeoutId) {
                    clearTimeout(autoScrollTimeoutId);
                    autoScrollInProgress = false;
                    console.log(`New child item click - override delayed dimming`);
                }
                
                console.log(`CLICK EVENT: ${child.title} (${child.type}) - children: ${child.children?.length || 0}`);
                
                // Check if this is a nested item
                const isNestedItem = this.closest('.child-nested-items') !== null;
                if (isNestedItem) {
                    console.log(`=== NESTED ITEM CLICK ===`);
                    console.log(`Nested item: "${child.title}"`);
                    const parentExpanded = this.closest('.child-expanded-details');
                    if (parentExpanded) {
                        const parentTitle = parentExpanded.previousElementSibling?.querySelector('.child-title')?.textContent || 'Unknown';
                        console.log(`Parent item: "${parentTitle}"`);
                    }
                }
                
                // Special debug for Override items - both primary and nested
                if (child.title && child.title.toLowerCase().includes('override')) {
                    console.log(`OVERRIDE CLICK: Attempting to expand "${child.title}"`);
                    console.log(`Override has expandable content: ${child.description ? 'YES (description)' : 'NO'}`);
                    console.log(`Override description: "${child.description?.substring(0, 50) || 'None'}..."`);
                    if (child.children && child.children.length > 0) {
                        console.log(`Override has ${child.children.length} children to show`);
                        child.children.forEach((c, idx) => console.log(`  ${idx}: ${c.title} (${c.type})`));
                    }
                    
                    // Check if this is a nested Override item (Override Dimensions/Override text)
                    if (isNestedItem) {
                        console.log(`=== NESTED OVERRIDE CLICK ===`);
                        console.log(`This is a nested Override item that should expand with description and auto-scroll`);
                    }
                    
                    // Check if this is a nested Override item (Override Dimensions/Override text)
                    const parentCard = this.closest('.package-card');
                    if (parentCard) {
                        console.log(`Override item is inside card: ${parentCard.querySelector('.card-title')?.textContent || 'Unknown'}`);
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
        console.log(`=== AUTO-SCROLL FUNCTION CALLED ===`);
        console.log(`childElement:`, childElement);
        console.log(`detailsPanel:`, detailsPanel);
        
        // Set auto-scroll state tracking
        autoScrollInProgress = true;
        console.log(`Auto-scroll flag set to true - dimming will be delayed for 2 seconds`);
        
        if (!childElement || !detailsPanel) {
            console.error(`Missing elements - childElement: ${!!childElement}, detailsPanel: ${!!detailsPanel}`);
            autoScrollInProgress = false;
            return;
        }
        
        const viewport = window;
        const viewportHeight = viewport.innerHeight;
        const viewportTop = viewport.pageYOffset || document.documentElement.scrollTop;
        
        const childTitle = childElement.querySelector('.child-title')?.textContent || 'Unknown item';
        const isOverrideItem = childTitle.toLowerCase().includes('override');
        
        // Check if this is a nested Override item (nested inside another expanded item)
        const isNestedItem = childElement.closest('.child-nested-items') !== null;
        const parentExpandedItem = childElement.closest('.child-expanded-details');
        
        console.log(`=== AUTO-SCROLL DEBUG${isOverrideItem ? ' (OVERRIDE ITEM)' : ''}${isNestedItem ? ' (NESTED)' : ''} ===`);
        console.log(`Item being scrolled: "${childTitle}"`);
        console.log(`Is nested item: ${isNestedItem}`);
        if (isNestedItem && parentExpandedItem) {
            const parentTitle = parentExpandedItem.previousElementSibling?.querySelector('.child-title')?.textContent || 'Unknown parent';
            console.log(`Parent expanded item: "${parentTitle}"`);
        }
        console.log(`Viewport height: ${viewportHeight}`);
        console.log(`Current scroll position: ${viewportTop}`);
        
        // Check if page is scrollable
        const pageHeight = Math.max(
            document.body.scrollHeight,
            document.body.offsetHeight,
            document.documentElement.clientHeight,
            document.documentElement.scrollHeight,
            document.documentElement.offsetHeight
        );
        console.log(`Page height: ${pageHeight}, viewport height: ${viewportHeight}, scrollable: ${pageHeight > viewportHeight}`);
        
        if (pageHeight <= viewportHeight) {
            console.warn(`Page is not scrollable - content fits within viewport`);
            return;
        }
        
        // Get the bounds of the expanded content
        const childRect = childElement.getBoundingClientRect();
        const panelRect = detailsPanel.getBoundingClientRect();
        
        console.log(`Child element rect:`, childRect);
        console.log(`Panel rect:`, panelRect);
        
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
        const finalScrollTop = Math.max(0, targetScrollTop);
        console.log(`Executing scroll to position ${finalScrollTop}`);
        
        // Store current scroll position to verify if scroll actually happened
        const scrollBefore = window.pageYOffset || document.documentElement.scrollTop;
        console.log(`Current scroll position before attempt: ${scrollBefore}`);
        
        // Add comprehensive scroll debugging
        console.log(`=== SCROLL ENVIRONMENT DEBUG ===`);
        console.log(`window.pageYOffset: ${window.pageYOffset}`);
        console.log(`document.documentElement.scrollTop: ${document.documentElement.scrollTop}`);
        console.log(`document.body.scrollTop: ${document.body.scrollTop}`);
        console.log(`document.documentElement.scrollHeight: ${document.documentElement.scrollHeight}`);
        console.log(`document.documentElement.clientHeight: ${document.documentElement.clientHeight}`);
        console.log(`document.body.scrollHeight: ${document.body.scrollHeight}`);
        console.log(`document.body.clientHeight: ${document.body.clientHeight}`);
        console.log(`document.body.style.overflow: "${document.body.style.overflow}"`);
        console.log(`document.documentElement.style.overflow: "${document.documentElement.style.overflow}"`);
        const bodyComputedStyle = window.getComputedStyle(document.body);
        const htmlComputedStyle = window.getComputedStyle(document.documentElement);
        console.log(`Computed body overflow: "${bodyComputedStyle.overflow}"`);
        console.log(`Computed html overflow: "${htmlComputedStyle.overflow}"`);
        console.log(`=== END SCROLL ENVIRONMENT DEBUG ===`);
        
        // Try multiple scroll methods to ensure it works
        let scrollSuccess = false;
        try {
            // Method 1: scrollTo with smooth behavior
            window.scrollTo({
                top: finalScrollTop,
                behavior: 'smooth'
            });
            console.log(`Method 1 (scrollTo smooth) executed - target: ${finalScrollTop}`);
            
            // Verify scroll happened after a delay
            setTimeout(() => {
                const scrollAfter = window.pageYOffset || document.documentElement.scrollTop;
                console.log(`SCROLL VERIFICATION: before=${scrollBefore}, after=${scrollAfter}, target=${finalScrollTop}`);
                const scrollDiff = Math.abs(scrollAfter - scrollBefore);
                if (scrollDiff < 10 && Math.abs(scrollAfter - finalScrollTop) > 50) {
                    console.warn(`Smooth scroll appears to have failed - trying instant scroll backup`);
                    // Try instant scroll as backup
                    try {
                        window.scrollTo(0, finalScrollTop);
                        console.log(`Backup instant scroll executed to position: ${finalScrollTop}`);
                        
                        // Double-check after instant scroll
                        setTimeout(() => {
                            const scrollFinal = window.pageYOffset || document.documentElement.scrollTop;
                            console.log(`Final scroll position after backup: ${scrollFinal}`);
                            
                            if (Math.abs(scrollFinal - finalScrollTop) > 50) {
                                console.error(`Both smooth and instant scroll failed! Trying alternative methods...`);
                                
                                // Try scrolling the main container directly
                                const mainContainer = document.querySelector('.main-container');
                                if (mainContainer) {
                                    console.log(`Trying to scroll main container...`);
                                    mainContainer.scrollTop = finalScrollTop;
                                    console.log(`Main container scrollTop set to: ${finalScrollTop}`);
                                }
                                
                                // Try document.body.scrollTop
                                document.body.scrollTop = finalScrollTop;
                                console.log(`Document body scrollTop set to: ${finalScrollTop}`);
                                
                                // Final verification
                                setTimeout(() => {
                                    const scrollUltimate = window.pageYOffset || document.documentElement.scrollTop;
                                    console.log(`Ultimate scroll position after all attempts: ${scrollUltimate}`);
                                }, 100);
                            }
                        }, 100);
                    } catch (e) {
                        console.error(`Backup instant scroll failed:`, e);
                    }
                } else {
                    console.log(`Scroll appears successful - moved ${scrollDiff} pixels`);
                }
            }, 600); // Wait longer for smooth scroll to complete
            
            scrollSuccess = true;
        } catch (e) {
            console.error(`Method 1 failed:`, e);
            try {
                // Method 2: scrollTo instant
                window.scrollTo(0, finalScrollTop);
                console.log(`Method 2 (scrollTo instant) executed`);
                scrollSuccess = true;
            } catch (e2) {
                console.error(`Method 2 failed:`, e2);
                try {
                    // Method 3: document.documentElement.scrollTop
                    document.documentElement.scrollTop = finalScrollTop;
                    console.log(`Method 3 (documentElement.scrollTop) executed`);
                    scrollSuccess = true;
                } catch (e3) {
                    console.error(`All scroll methods failed:`, e3);
                }
            }
        }
        
        // Fallback: Try scrollIntoView on the clicked element
        if (!scrollSuccess) {
            try {
                console.log(`Trying fallback scrollIntoView method`);
                childElement.scrollIntoView({ 
                    behavior: 'smooth', 
                    block: 'start',
                    inline: 'nearest'
                });
                console.log(`Fallback scrollIntoView executed`);
            } catch (e4) {
                console.error(`Fallback scrollIntoView failed:`, e4);
            }
        }
        
        console.log(`Auto-scrolled to position "${childTitle}" content at top of viewport`);
        if (isOverrideItem) {
            console.log(`=== OVERRIDE AUTO-SCROLL COMPLETED ===`);
        }
        if (isNestedItem) {
            console.log(`=== NESTED ITEM AUTO-SCROLL COMPLETED ===`);
        }
        
        // Clear any existing timeout and set a 2-second delay before enabling dimming
        if (autoScrollTimeoutId) {
            clearTimeout(autoScrollTimeoutId);
        }
        autoScrollTimeoutId = setTimeout(() => {
            autoScrollInProgress = false;
            console.log(`Auto-scroll delay complete - dimming now enabled`);
        }, 2000); // 2 second delay
        
        console.log(`=== END AUTO-SCROLL DEBUG ===`);
    }

    // Auto-scroll function to ensure a main card is fully visible
    function scrollToEnsureCardVisible(cardElement) {
        // Set auto-scroll state tracking
        autoScrollInProgress = true;
        console.log(`Card auto-scroll flag set to true - dimming will be delayed for 2 seconds`);
        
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
        
        // Clear any existing timeout and set a 2-second delay before enabling dimming
        if (autoScrollTimeoutId) {
            clearTimeout(autoScrollTimeoutId);
        }
        autoScrollTimeoutId = setTimeout(() => {
            autoScrollInProgress = false;
            console.log(`Card auto-scroll delay complete - dimming now enabled`);
        }, 2000); // 2 second delay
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
        
        // Enhanced debug for Override items
        if (childData.title && childData.title.toLowerCase().includes('override')) {
            console.log(`=== EXPANDING OVERRIDE ITEM: "${childData.title}" ===`);
            console.log(`Item type: ${childData.type}`);
            console.log(`Has description: ${childData.description ? 'YES' : 'NO'}`);
            console.log(`Description length: ${childData.description?.length || 0}`);
            console.log(`Has children: ${childData.children?.length || 0}`);
        }
        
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
            console.log(`Setting up auto-scroll timeout for: ${childData.title}`);
            // Check if element is still visible and expanded before scrolling
            if (childElement.classList.contains('expanded') && detailsPanel.classList.contains('show')) {
                scrollToEnsureVisible(childElement, detailsPanel);
            } else {
                console.warn(`Element not properly expanded, skipping auto-scroll for: ${childData.title}`);
            }
        }, 300); // Increased timeout to allow expansion animation to complete
        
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
                    
                    // Special debug for Override nested items
                    if (nestedChild.title && nestedChild.title.toLowerCase().includes('override')) {
                        console.log(`=== CREATING NESTED OVERRIDE ITEM ===`);
                        console.log(`Title: "${nestedChild.title}"`);
                        console.log(`Type: ${nestedChild.type}`);
                        console.log(`Has description: ${!!nestedChild.description}`);
                        console.log(`Description length: ${nestedChild.description?.length || 0}`);
                        console.log(`Parent item: ${childData.title}`);
                    }
                    
                    const nestedCard = createChildItem(nestedChild, index);
                    if (nestedCard) {
                        nestedContainer.appendChild(nestedCard);
                        actualNestedCreated++;
                        
                        // Special verification for Override nested items
                        if (nestedChild.title && nestedChild.title.toLowerCase().includes('override')) {
                            console.log(`Nested Override item created successfully: ${nestedChild.title}`);
                            console.log(`Has expandable class: ${nestedCard.classList.contains('expandable')}`);
                            console.log(`Has click handler: ${nestedCard.onclick ? 'YES' : 'NO'}`);
                        }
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
        
        // Helper function to apply focus with auto-scroll delay check
        function applyCardFocus(targetCard) {
            if (autoScrollInProgress) {
                console.log(`Auto-scroll in progress - delaying dimming effect for 2 seconds`);
                return; // Don't apply dimming while auto-scroll is active
            }
            
            // Clear any existing focused card
            cards.forEach(c => c.classList.remove('card-focused'));
            
            // Set target card as focused
            targetCard.classList.add('card-focused');
            cardsContainer.classList.add('has-focus');
        }
        
        // Helper function to clear focus with auto-scroll delay check
        function clearCardFocus() {
            if (autoScrollInProgress) {
                console.log(`Auto-scroll in progress - maintaining current focus state`);
                return; // Don't clear focus while auto-scroll is active
            }
            
            cards.forEach(card => card.classList.remove('card-focused'));
            cardsContainer.classList.remove('has-focus');
        }
        
        // Remove any existing focus states
        cardsContainer.classList.remove('has-focus');
        cards.forEach(card => card.classList.remove('card-focused'));
        
        cards.forEach(card => {
            // Add mouseenter event for fast focus
            card.addEventListener('mouseenter', function() {
                applyCardFocus(this);
            });
        });
        
        // Add mouseleave for the entire cards container to clear focus
        cardsContainer.addEventListener('mouseleave', function() {
            clearCardFocus();
        });
        
        // Handle child item interactions to maintain card focus
        document.addEventListener('click', function(event) {
            const clickedCard = event.target.closest('.item-card');
            if (clickedCard) {
                // Override delayed dimming on new click
                if (autoScrollTimeoutId) {
                    clearTimeout(autoScrollTimeoutId);
                    autoScrollInProgress = false;
                    console.log(`New card click - override delayed dimming`);
                }
                
                applyCardFocus(clickedCard);
                
                // Auto-scroll to ensure the clicked card is fully visible
                setTimeout(() => {
                    scrollToEnsureCardVisible(clickedCard);
                }, 50); // Reduced delay for more responsive scrolling
            }
        });
    }
});