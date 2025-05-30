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
    
    // Build package navigation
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
                document.querySelectorAll('.package-button').forEach(btn => btn.classList.remove('active'));
                this.classList.add('active');
                
                activePackage = parseInt(this.dataset.index);
                activeTab = null;
                activePanel = null;
                
                buildTabFlyout(activePackage);
                resetPanelAndCards();
            });
            
            packageNav.appendChild(button);
        });
        
        // Activate first package by default
        if (treeData.length > 0) {
            const firstButton = packageNav.querySelector('.package-button');
            if (firstButton) firstButton.click();
        }
    }
    
    // Build tab navigation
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
        });
    }
    
    // Build panel navigation - modified to handle nested object structure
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
            
            const panels = processChildren(tab.children).filter(item => 
                item.type && (item.type.toLowerCase() === 'panel' || 
                item.type.toLowerCase().endsWith('.panel'))
            );
            
            if (panels.length === 0) {
                panelFlyout.innerHTML = `<div class="empty-message">
                    No panels found in ${tab.title}. Available types: 
                    ${tab.children && typeof tab.children === 'object' && tab.children.type ? 
                      tab.children.type : 'Unknown'}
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
    
    // Build cards display - modified to handle nested structure
    function buildCardsDisplay(packageIndex, tabIndex, panelIndex) {
        cardsDisplay.innerHTML = '<div class="empty-message">Loading items...</div>';
        
        // Delay rendering to allow for transition effect
        setTimeout(() => {
            fadeElement(cardsDisplay, () => {
                cardsDisplay.innerHTML = '';
                
                const pkg = treeData[packageIndex];
                if (!pkg) return;
                
                // Process children, handling both arrays and objects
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
                
                const panels = processChildren(tab.children).filter(item => 
                    item.type && (item.type.toLowerCase() === 'panel' || 
                    item.type.toLowerCase().endsWith('.panel'))
                );
                
                if (panelIndex >= panels.length) return;
                
                const panel = panels[panelIndex];
                if (!panel) return;
                
                const items = processChildren(panel.children);
                
                if (items.length === 0) {
                    cardsDisplay.innerHTML = '<div class="empty-message">No items in this panel</div>';
                    return;
                }
                
                // Use a document fragment for better performance
                const fragment = document.createDocumentFragment();
                
                // Create and append cards without any limits or delays between cards
                items.forEach((item) => {
                    const card = createItemCard(item);
                    fragment.appendChild(card);
                });
                
                // Append all cards at once for smoother rendering
                cardsDisplay.appendChild(fragment);
                
                // Add visibility class after a short delay for animation
                setTimeout(() => {
                    document.querySelectorAll('.item-card').forEach(card => {
                        card.classList.add('card-visible');
                    });
                }, 50);
            });
        }, 200);
    }
    
    function fadeElement(element, callback) {
        element.style.opacity = 0;
        setTimeout(() => {
            callback();
            element.style.opacity = 1;
        }, 100);
    }
    
    function resetPanelAndCards() {
        panelFlyout.innerHTML = '<div class="empty-message">Select a tab to view panels</div>';
        cardsDisplay.innerHTML = '<div class="empty-message">Select a panel to view items</div>';
    }
    
    function resetCards() {
        cardsDisplay.innerHTML = '<div class="empty-message">Select a panel to view items</div>';
    }
    
    // Helper function to create cards for each item
    function createItemCard(item) {
        const card = document.createElement('div');
        card.className = 'item-card';
        card.dataset.type = item.type;
        
        // Add type-specific class for styling
        const typeClass = item.type.toLowerCase().replace(/[^\w-]/g, '');
        card.classList.add(`${typeClass}-card`);
        
        // Create card header with icon and title
        const cardHeader = document.createElement('div');
        cardHeader.className = 'card-header';
        
        // Add icon if available with enhanced error handling
        if (item.icon) {
            const iconImg = document.createElement('img');
            iconImg.className = 'card-icon';
            
            // Fix icon path - convert backslashes to forward slashes and make relative
            let fixedIconPath = item.icon.replace(/\\/g, '/');
            
            // Adjust the path to correctly locate the icons - fix the path structure
            // The current path conversion seems to be incorrect
            fixedIconPath = fixedIconPath.replace(/^C:\/Tinker\/pyRevit\/Project Vega\/JPCVega\/pyRevit\/extensions\//, './');
            // If that doesn't work, try a simpler approach
            if (fixedIconPath.includes('/pyRevit/extensions/')) {
                fixedIconPath = './' + fixedIconPath.split('/pyRevit/extensions/')[1];
            }
            
            console.log(`Fixed icon path: ${fixedIconPath}`);
            
            iconImg.src = fixedIconPath;
            iconImg.alt = `${item.title} icon`;
            
            iconImg.onerror = function() {
                console.warn(`Failed to load icon: ${fixedIconPath} for ${item.title}`);
                this.onerror = null;
                this.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 24 24"%3E%3Cpath fill="%23666" d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10s10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8s8 3.59 8 8s-3.59 8-8 8zm-1-13h2v6h-2zm0 8h2v2h-2z"/%3E%3C/svg%3E';
                this.style.opacity = '0.5';
            };
            cardHeader.appendChild(iconImg);
        } else {
            const iconPlaceholder = document.createElement('div');
            iconPlaceholder.className = 'card-icon-placeholder';
            iconPlaceholder.innerHTML = `<div class="placeholder-icon ${typeClass}-icon"></div>`;
            cardHeader.appendChild(iconPlaceholder);
        }
        
        // Add title with type indicator
        const titleEl = document.createElement('h3');
        titleEl.className = 'card-title';
        titleEl.innerHTML = `${item.title || 'Untitled'} <span class="item-type">${item.type}</span>`;
        cardHeader.appendChild(titleEl);
        
        card.appendChild(cardHeader);
        
        // Add description if available with better formatting and YAML hint for missing descriptions
        if (item.description) {
            console.log(`Adding description for ${item.title}: ${item.description.substring(0, 50)}...`);
            const descEl = document.createElement('div');
            descEl.className = 'card-description';
            
            // Format description text - handle newlines and URLs
            const formattedDesc = item.description
                .replace(/\n/g, '<br>')
                .replace(/\b(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
                
            descEl.innerHTML = formattedDesc;
            card.appendChild(descEl);
        } else {
            // Show placeholder with YAML tip
            const placeholderDesc = document.createElement('div');
            placeholderDesc.className = 'card-description placeholder-description';
            
            // Add specific guidance based on item type
            let yamlTip = '';
            if (item.type.toLowerCase().includes('button')) {
                yamlTip = `Add a <code>tooltip:</code> field to the config.yaml or bundle.yaml file in:<br>
                <code>${item.icon ? item.icon.replace(/\/icon\.png$/i, '') : 'the button directory'}</code>`;
            } else if (item.type.toLowerCase().includes('pulldown') || item.type.toLowerCase().includes('stack')) {
                yamlTip = `Add a <code>tooltip:</code> field to the config.yaml or bundle.yaml file for this ${item.type}`;
            } else {
                yamlTip = 'Add a tooltip field to the YAML configuration file.';
            }
            
            placeholderDesc.innerHTML = `
                <p>No description available.</p>
                <div class="yaml-tip">${yamlTip}</div>
            `;
            card.appendChild(placeholderDesc);
        }
        
        // Add children if present with enhanced visualization
        if (item.children && item.children.length > 0) {
            const childrenContainer = document.createElement('div');
            childrenContainer.className = 'card-children';
            
            // Add a header for the children section
            const childrenHeader = document.createElement('div');
            childrenHeader.className = 'children-header';
            childrenHeader.innerHTML = `<h4>Contained Items (${item.children.length})</h4>`;
            childrenContainer.appendChild(childrenHeader);
            
            // Process children, handling both arrays and objects
            const processChildren = (child) => {
                if (Array.isArray(child)) return child;
                if (child && typeof child === 'object' && child.type) {
                    return [child];
                }
                return [];
            };
            
            const children = processChildren(item.children);
            
            // Create a collapsed list of child items with better type visualization
            children.forEach(child => {
                const childItem = document.createElement('div');
                const childTypeClass = child.type.toLowerCase().replace(/[^\w-]/g, '');
                childItem.className = `child-item ${childTypeClass}-item`;
                
                // Add type indicator
                const typeIndicator = document.createElement('span');
                typeIndicator.className = `child-type-indicator ${childTypeClass}-indicator`;
                typeIndicator.textContent = getTypeShortName(child.type);
                childItem.appendChild(typeIndicator);
                
                // Add title
                const childTitle = document.createElement('span');
                childTitle.className = 'child-title';
                childTitle.textContent = child.title || 'Untitled';
                childItem.appendChild(childTitle);
                
                // Add indicator for expandable content
                if (child.description || child.icon) {
                    const expandIndicator = document.createElement('span');
                    expandIndicator.className = 'expand-indicator';
                    expandIndicator.innerHTML = '▼';
                    childItem.appendChild(expandIndicator);
                }
                
                // Add expand/collapse functionality for child items
                childItem.addEventListener('click', function(e) {
                    e.stopPropagation();
                    this.classList.toggle('expanded');
                    
                    // Update expand indicator
                    const indicator = this.querySelector('.expand-indicator');
                    if (indicator) {
                        indicator.innerHTML = this.classList.contains('expanded') ? '▲' : '▼';
                    }
                    
                    // Create and populate expanded details if not already done
                    if (!this.querySelector('.child-expanded-details')) {
                        const details = document.createElement('div');
                        details.className = 'child-expanded-details';
                        
                        // Add child icon if available with better error handling
                        if (child.icon) {
                            const childIcon = document.createElement('img');
                            childIcon.className = 'child-icon';
                            childIcon.src = child.icon;
                            childIcon.alt = `${child.title} icon`;
                            childIcon.onerror = function() {
                                this.onerror = null;
                                this.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24"%3E%3Cpath fill="%23666" d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10s10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8s8 3.59 8 8s-3.59 8-8 8zm-1-13h2v6h-2zm0 8h2v2h-2z"/%3E%3C/svg%3E';
                                this.style.opacity = '0.3';
                            };
                            details.appendChild(childIcon);
                        }
                        
                        // Add child type info
                        const typeInfo = document.createElement('div');
                        typeInfo.className = 'child-type-info';
                        typeInfo.innerHTML = `<span class="child-type-label">${child.type}</span>`;
                        details.appendChild(typeInfo);
                        
                        // Add child description if available with better formatting
                        if (child.description) {
                            const childDesc = document.createElement('div');
                            childDesc.className = 'child-description';
                            
                            // Format description text - handle newlines and URLs
                            const formattedChildDesc = child.description
                                .replace(/\n/g, '<br>')
                                .replace(/\b(https?:\/\/[^\s]+)/g, '<a href="$1" target="_blank" rel="noopener noreferrer">$1</a>');
                                
                            childDesc.innerHTML = formattedChildDesc;
                            details.appendChild(childDesc);
                        } else {
                            const placeholderChildDesc = document.createElement('div');
                            placeholderChildDesc.className = 'child-description placeholder-description';
                            placeholderChildDesc.textContent = 'No description available';
                            details.appendChild(placeholderChildDesc);
                        }
                        
                        // Add the YAML path info for developers
                        const yamlPathInfo = document.createElement('div');
                        yamlPathInfo.className = 'yaml-path-info';
                        
                        // Extract path from icon if available
                        let yamlPath = '';
                        if (child.icon) {
                            yamlPath = child.icon.replace(/\/icon\.png$/i, '');
                            yamlPath = `${yamlPath}/config.yaml or ${yamlPath}/bundle.yaml`;
                        } else {
                            yamlPath = "Button or element directory";
                        }
                        
                        yamlPathInfo.innerHTML = `
                            <div class="yaml-path-title">Developer Info</div>
                            <code>${yamlPath}</code>
                        `;
                        details.appendChild(yamlPathInfo);
                        
                        this.appendChild(details);
                        
                        // Animate the details expansion
                        setTimeout(() => {
                            details.style.maxHeight = details.scrollHeight + 'px';
                            details.style.opacity = '1';
                            details.style.padding = '10px';
                        }, 10);
                    } else {
                        const details = this.querySelector('.child-expanded-details');
                        if (this.classList.contains('expanded')) {
                            details.style.maxHeight = details.scrollHeight + 'px';
                            details.style.opacity = '1';
                            details.style.padding = '10px';
                        } else {
                            details.style.maxHeight = '0';
                            details.style.opacity = '0';
                            details.style.padding = '0 10px';
                        }
                    }
                });
                
                childrenContainer.appendChild(childItem);
            });
            
            card.appendChild(childrenContainer);
        }
        
        return card;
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