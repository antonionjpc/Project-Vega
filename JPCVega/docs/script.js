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
        
        // Fixed description handling - problematic part
        if (item.description !== undefined) {  // Change condition to check for undefined instead of falsy
            // Create description element regardless of content
            const descriptionEl = document.createElement('div');
            descriptionEl.className = 'card-description';
            
            // Handle various forms of "null" values that might be in the data
            if (item.description === "null" || 
                item.description === null || 
                item.description === "None" || 
                item.description === "undefined" ||
                (typeof item.description === 'string' && item.description.trim() === "")) {
                // For empty descriptions, add a placeholder instead of hiding
                descriptionEl.textContent = `No description available`;
                descriptionEl.classList.add('placeholder-description');
            } else {
                // Set the text content for valid descriptions
                descriptionEl.textContent = item.description;
            }
            
            // Always make descriptions visible
            descriptionEl.style.display = 'block';
            card.appendChild(descriptionEl);
        }
        
        // Add children if present - show all without any cap
        if (item.children && item.children.length > 0) {
            const childrenContainer = document.createElement('div');
            childrenContainer.className = 'card-children';
            
            // Show all children without limits
            item.children.forEach((child) => {
                const childEl = document.createElement('div');
                childEl.className = 'child-item';
                childEl.dataset.type = child.type || 'unknown';
                
                // Add child title
                const childTitle = document.createElement('span');
                childTitle.className = 'child-title';
                childTitle.textContent = child.title || 'Untitled';
                childEl.appendChild(childTitle);
                
                // Add child type badge
                const childType = document.createElement('span');
                childType.className = 'child-type';
                childType.textContent = child.type || 'unknown';
                childEl.appendChild(childType);
                
                // Add description tooltip if available
                if (child.description && child.description !== "null" && child.description !== null) {
                    childEl.title = child.description;
                    childEl.style.cursor = 'help';
                }
                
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