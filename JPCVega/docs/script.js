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
            if (!pkg || !pkg.children || pkg.children.length === 0) {
                tabFlyout.innerHTML = '<div class="empty-message">No tabs available</div>';
                return;
            }
            
            const tabs = pkg.children.filter(item => 
                item.type && (item.type.toLowerCase() === 'tab' || 
                item.type.toLowerCase().endsWith('.tab'))
            );
            
            if (tabs.length === 0) {
                tabFlyout.innerHTML = `<div class="empty-message">
                    No tabs found in ${pkg.title}. Available types: 
                    ${pkg.children.map(c => c.type).join(', ')}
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
    
    // Build panel navigation
    function buildPanelFlyout(packageIndex, tabIndex) {
        fadeElement(panelFlyout, () => {
            panelFlyout.innerHTML = '';
            
            const pkg = treeData[packageIndex];
            if (!pkg || !pkg.children) return;
            
            const tabs = pkg.children.filter(item => 
                item.type && (item.type.toLowerCase() === 'tab' || 
                item.type.toLowerCase().endsWith('.tab'))
            );
            
            if (tabIndex >= tabs.length) return;
            
            const tab = tabs[tabIndex];
            if (!tab || !tab.children || tab.children.length === 0) {
                panelFlyout.innerHTML = '<div class="empty-message">No panels available</div>';
                return;
            }
            
            const panels = tab.children.filter(item => 
                item.type && (item.type.toLowerCase() === 'panel' || 
                item.type.toLowerCase().endsWith('.panel'))
            );
            
            if (panels.length === 0) {
                panelFlyout.innerHTML = `<div class="empty-message">
                    No panels found in ${tab.title}. Available types: 
                    ${tab.children.map(c => c.type).join(', ')}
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
    
    // Helper functions
    // Helper function to create cards showing all content
    function createItemCard(item) {
        const card = document.createElement('div');
        card.className = 'item-card';
        card.dataset.type = item.type || 'unknown';
        
        // Stagger animation based on position
        card.style.animationDelay = `${Math.random() * 0.5}s`;
        
        // Create header
        const header = document.createElement('div');
        header.className = 'card-header';
        
        // Add icon with proper sizing based on component type
        if (item.icon && item.icon !== "") {
            const icon = document.createElement('img');
            icon.className = 'card-icon';
            
            // Convert backslashes to forward slashes for web paths
            let iconPath = item.icon.replace(/\\/g, '/');
            
            // Extract just the filename for potential future use with icon server
            const iconFilename = iconPath.split('/').pop();
            
            icon.src = iconPath;
            icon.alt = `${item.title} icon`;
            icon.setAttribute('loading', 'eager'); // Change to eager loading to avoid browser warnings
            icon.onerror = function() {
                this.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23aaa"%3E%3Cpath d="M12 2L2 22h20L12 2zm0 4l7 14H5l7-14z"%3E%3C/path%3E%3C/svg%3E';
                this.style.padding = '5px';
            };
            header.appendChild(icon);
        } else {
            const iconPlaceholder = document.createElement('div');
            iconPlaceholder.className = 'card-icon placeholder';
            iconPlaceholder.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 2L2 22h20L12 2zm0 4l7 14H5l7-14z"></path></svg>';
            header.appendChild(iconPlaceholder);
        }
        
        // Add title
        const titleEl = document.createElement('div');
        titleEl.className = 'card-title';
        titleEl.textContent = item.title || 'Untitled';
        header.appendChild(titleEl);
        
        // Add type badge
        const typeEl = document.createElement('div');
        typeEl.className = 'card-type';
        typeEl.dataset.type = item.type || 'unknown';
        typeEl.textContent = item.type || 'unknown';
        header.appendChild(typeEl);
        
        card.appendChild(header);
        
        // Always create and add a description element for every item
        const descriptionEl = document.createElement('div');
        descriptionEl.className = 'card-description';
        
        // Handle null/empty descriptions with placeholder text
        if (!item.description || 
            item.description === "null" || 
            item.description === null || 
            item.description === "None" || 
            item.description === "undefined" ||
            (typeof item.description === 'string' && item.description.trim() === "")) {
            descriptionEl.textContent = `No description available`;
            descriptionEl.classList.add('placeholder-description');
        } else {
            descriptionEl.textContent = item.description;
        }
        
        // Always display the description
        card.appendChild(descriptionEl);
        
        // Add children if present - show all without any cap
        if (item.children && item.children.length > 0) {
            const childrenContainer = document.createElement('div');
            childrenContainer.className = 'card-children';
            
            // Add explanation box about YAML tooltips ONLY if there are missing descriptions
            if (item.type && (item.type.toLowerCase().includes('pulldown') || item.type.toLowerCase().includes('stack'))) {
                // Check if any children are missing descriptions before showing the help box
                const hasMissingDescriptions = item.children.some(child => 
                    !child.description || 
                    child.description === "null" || 
                    child.description === null || 
                    child.description === "undefined" ||
                    child.description === "None" ||
                    (typeof child.description === 'string' && child.description.trim() === "")
                );
                
                // Only show the help box if there are actually missing descriptions
                if (hasMissingDescriptions) {
                    const yamlInfoBox = document.createElement('div');
                    yamlInfoBox.className = 'yaml-info-box';
                    yamlInfoBox.innerHTML = `
                        <div class="yaml-info-title">📝 About Missing Descriptions</div>
                        <p>Button descriptions are stored in <code>config.yaml</code> files within each button's folder. 
                        These should be extracted during documentation generation.</p>
                        <details>
                            <summary>How to populate descriptions from YAML</summary>
                            <div class="yaml-code-example">
                                <p>For each button, check for a <code>config.yaml</code> file and extract the <code>tooltip</code> field:</p>
                                <code>
                                # Example config.yaml in a button folder:<br>
                                title: "Button Name"<br>
                                tooltip: "This text should appear as the description"<br>
                                </code>
                            </div>
                        </details>
                    `;
                    childrenContainer.appendChild(yamlInfoBox);
                }
            }
            
            // Show all children without limits
            item.children.forEach((child) => {
                // Create the child element with expandable functionality
                const childEl = document.createElement('div');
                childEl.className = 'child-item';
                
                // Determine item type for special handling
                const childType = child.type ? child.type.toLowerCase() : '';
                childEl.dataset.type = childType;
                
                // Add special classes for button types
                if (childType.includes('pushbutton')) {
                    childEl.classList.add('pushbutton-item');
                    // Store path for potential YAML fetching
                    if (child.icon) {
                        const pathParts = child.icon.split('\\');
                        const buttonFolderIndex = pathParts.findIndex(part => part.endsWith('.pushbutton'));
                        if (buttonFolderIndex !== -1) {
                            const yamlPath = pathParts.slice(0, buttonFolderIndex + 1).join('\\') + '\\config.yaml';
                            childEl.dataset.yamlPath = yamlPath;
                        }
                    }
                } else if (childType.includes('smartbutton')) {
                    childEl.classList.add('smartbutton-item');
                    // Similar path extraction for smartbuttons
                    if (child.icon) {
                        const pathParts = child.icon.split('\\');
                        const buttonFolderIndex = pathParts.findIndex(part => part.endsWith('.smartbutton'));
                        if (buttonFolderIndex !== -1) {
                            const yamlPath = pathParts.slice(0, buttonFolderIndex + 1).join('\\') + '\\config.yaml';
                            childEl.dataset.yamlPath = yamlPath;
                        }
                    }
                }
                
                // Add title
                const childTitle = document.createElement('div');
                childTitle.className = 'child-title';
                childTitle.textContent = child.title || 'Untitled';
                childEl.appendChild(childTitle);
                
                // Add description for child items as well
                const childDesc = document.createElement('small');
                childDesc.className = 'child-description';
                
                if (!child.description || 
                    child.description === "null" || 
                    child.description === null ||
                    child.description === "None" || 
                    child.description === "undefined" ||
                    (typeof child.description === 'string' && child.description.trim() === "")) {
                    childDesc.textContent = "(No description available)";
                    childDesc.classList.add('placeholder-description');
                } else {
                    // Make sure we're displaying the description text properly
                    childDesc.textContent = child.description;
                    // Remove any placeholder styling that might have been applied
                    childDesc.classList.remove('placeholder-description');
                }
                
                // Create expandable details with enhanced button information
                const expandedDetails = document.createElement('div');
                expandedDetails.className = 'child-expanded-details';
                
                // Create a better layout for expanded content
                const expandedLayout = document.createElement('div');
                expandedLayout.className = 'expanded-layout';
                
                // Add icon with enhanced visibility and proper sizing
                if (child.icon && child.icon !== "") {
                    const iconContainer = document.createElement('div');
                    iconContainer.className = 'expanded-icon-container';
                    
                    const childIcon = document.createElement('img');
                    childIcon.className = 'child-icon';
                    childIcon.src = child.icon.replace(/\\/g, '/');
                    childIcon.alt = `${child.title} icon`;
                    childIcon.setAttribute('loading', 'lazy');
                    childIcon.onerror = function() {
                        this.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23aaa"%3E%3Cpath d="M12 2L2 22h20L12 2zm0 4l7 14H5l7-14z"%3E%3C/path%3E%3C/svg%3E';
                        this.classList.add('icon-fallback');
                    };
                    
                    iconContainer.appendChild(childIcon);
                    expandedLayout.appendChild(iconContainer);
                }
                
                // Create content container for text parts
                const textContainer = document.createElement('div');
                textContainer.className = 'expanded-text-container';
                
                // Add button-specific info and path details
                if (childType.includes('button')) {
                    const buttonTypeInfo = document.createElement('div');
                    buttonTypeInfo.className = 'button-type-info';
                    buttonTypeInfo.textContent = childType.includes('push') ? 'Push Button' : 
                                               childType.includes('smart') ? 'Smart Button' : 'Button';
                    textContainer.appendChild(buttonTypeInfo);
                    
                    // Add a note about YAML config if this is a button with missing description
                    if ((childType.includes('pushbutton') || childType.includes('smartbutton')) && 
                        (!child.description || child.description === "null" || child.description === null)) {
                        
                        const yamlInfo = document.createElement('div');
                        yamlInfo.className = 'yaml-path-info';
                        
                        if (child.icon) {
                            const pathParts = child.icon.split('\\');
                            const buttonFolder = pathParts.find(part => 
                                part.endsWith('.pushbutton') || part.endsWith('.smartbutton'));
                                
                            if (buttonFolder) {
                                yamlInfo.innerHTML = `
                                    <p>This button's description might be defined in a YAML file within:</p>
                                    <code>${buttonFolder}</code>
                                `;
                                textContainer.appendChild(yamlInfo);
                            }
                        }
                    }
                }
                
                // Add description in the expanded view
                const fullDesc = document.createElement('div');
                fullDesc.className = 'child-full-description';
                if (!child.description || 
                    child.description === "null" || 
                    child.description === null) {
                    fullDesc.textContent = "No description available";
                    fullDesc.classList.add('placeholder-description');
                } else {
                    fullDesc.textContent = child.description;
                }
                textContainer.appendChild(fullDesc);
                
                // Add script path info if available
                if (child.icon && (childType.includes('pushbutton') || childType.includes('smartbutton'))) {
                    const scriptInfo = document.createElement('div');
                    scriptInfo.className = 'script-path-info';
                    
                    // Extract script path from icon path
                    const iconPath = child.icon;
                    const scriptPath = iconPath.replace(/icon\.png$/, 'script.py');
                    
                    scriptInfo.innerHTML = `
                        <div class="script-path-title">Script Location:</div>
                        <code>${scriptPath}</code>
                    `;
                    
                    expandedDetails.appendChild(scriptInfo);
                }
                
                // If child has children, add them recursively
                if (child.children && child.children.length > 0) {
                    const nestedChildrenContainer = document.createElement('div');
                    nestedChildrenContainer.className = 'nested-children';
                    
                    const nestedTitle = document.createElement('div');
                    nestedTitle.className = 'nested-children-title';
                    nestedTitle.textContent = 'Contains:';
                    nestedChildrenContainer.appendChild(nestedTitle);
                    
                    child.children.forEach(nestedChild => {
                        const nestedItem = document.createElement('div');
                        nestedItem.className = 'nested-child-item';
                        
                        const nestedName = document.createElement('span');
                        nestedName.textContent = nestedChild.title;
                        nestedItem.appendChild(nestedName);
                        
                        const nestedType = document.createElement('span');
                        nestedType.className = 'nested-child-type';
                        nestedType.textContent = nestedChild.type;
                        nestedItem.appendChild(nestedType);
                        
                        nestedChildrenContainer.appendChild(nestedItem);
                    });
                    
                    expandedDetails.appendChild(nestedChildrenContainer);
                }
                
                childEl.appendChild(expandedDetails);
                
                // Enhanced event handlers - add ability to fetch YAML data on click
                childEl.addEventListener('click', function(e) {
                    // Close any other open items first
                    document.querySelectorAll('.child-item.expanded').forEach(item => {
                        if (item !== this) item.classList.remove('expanded');
                    });
                    
                    // Toggle expanded state
                    this.classList.toggle('expanded');
                    e.stopPropagation();
                    
                    // If this is a button item and description is missing, we could
                    // show a message suggesting how to include descriptions in the YAML
                    if (this.classList.contains('expanded') && 
                        (this.dataset.type.includes('pushbutton') || this.dataset.type.includes('smartbutton'))) {
                        
                        const descElement = this.querySelector('.child-full-description');
                        if (descElement && descElement.classList.contains('placeholder-description')) {
                            descElement.innerHTML += `<div class="yaml-tip">To add a description, edit the config.yaml file in the button's folder and add: <code>tooltip: Your description here</code></div>`;
                        }
                    }
                    
                    // Scroll to the expanded item smoothly
                    this.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                });
                
                childEl.addEventListener('mouseenter', function() {
                    // Add hover class to show preview
                    this.classList.add('hover-preview');
                });
                
                childEl.addEventListener('mouseleave', function() {
                    // Remove hover preview class
                    this.classList.remove('hover-preview');
                });
                
                childrenContainer.appendChild(childEl);
            });
            
            card.appendChild(childrenContainer);
        }
        
        return card;
    }
    
    // Build cards display with improved consistency
    function buildCardsDisplay(packageIndex, tabIndex, panelIndex) {
        cardsDisplay.innerHTML = '<div class="empty-message">Loading items...</div>';
        
        // Delay rendering to allow for transition effect
        setTimeout(() => {
            fadeElement(cardsDisplay, () => {
                cardsDisplay.innerHTML = '';
                
                const pkg = treeData[packageIndex];
                if (!pkg || !pkg.children) return;
                
                const tabs = pkg.children.filter(item => 
                    item.type && (item.type.toLowerCase() === 'tab' || 
                    item.type.toLowerCase().endsWith('.tab'))
                );
                
                if (tabIndex >= tabs.length) return;
                
                const tab = tabs[tabIndex];
                if (!tab || !tab.children) return;
                
                const panels = tab.children.filter(item => 
                    item.type && (item.type.toLowerCase() === 'panel' || 
                    item.type.toLowerCase().endsWith('.panel'))
                );
                
                if (panelIndex >= panels.length) return;
                
                const panel = panels[panelIndex];
                if (!panel || !panel.children || panel.children.length === 0) {
                    cardsDisplay.innerHTML = '<div class="empty-message">No items in this panel</div>';
                    return;
                }
                
                // Use a document fragment for better performance
                const fragment = document.createDocumentFragment();
                
                // Create and append cards without any limits or delays between cards
                panel.children.forEach((item) => {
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
});