"""Add or remove pyRevit extensions."""
#pylint: disable=E0401,W0703,W0613,C0103,C0111
import re
import os

from pyrevit import framework
from pyrevit import coreutils
from pyrevit import script
from pyrevit import forms
from pyrevit import extensions as exts
import pyrevit.extensions.extpackages as extpkgs

from pyrevit.userconfig import user_config


logger = script.get_logger()


class ExtensionPackageListItem:
    """Extension object that is used in Extensions list ui.

    Attributes:
        Type (str): Type of extension, Library or UI Tools
        Builtin (str): It package is builtin
        Name (str): Package name
        Desciption (str): Package description
        Author (str): Package author
        GitURL (str): Package git repository url
        URL (str): Package website url, optional
        Installed (str): Package is installed, Yes/No
        Status (str): Package is Enabled/Disabled. '--' if not installed
    """

    def __init__(self, locale, extension_package):
        """Initializing the Extension package list item.

        Args:
            locale (locale resources)
            extension_package (pyrevit.extensions.extpackages.ExtensionPackage):
        """

        self.locale = locale
        # ref to the pkg object received
        self.ext_pkg = extension_package
        # setting up pretty type name that shows up on the list
        self.Type = self.locale.get_locale_string("Extension.TypeUnknown")
        if self.ext_pkg.type == \
                exts.ExtensionTypes.LIB_EXTENSION:
            self.Type = self.locale.get_locale_string("Extension.TypeIronLibrary")
        elif self.ext_pkg.type == \
                exts.ExtensionTypes.UI_EXTENSION:
            self.Type = self.locale.get_locale_string("Extension.TypeUITools")

        # setting up other list data
        self.Builtin = self.ext_pkg.builtin
        self.RocketMode = self.ext_pkg.rocket_mode_compatible
        self.Name = self.ext_pkg.name
        self.Desciption = self.ext_pkg.description
        self.Author = self.ext_pkg.author
        self.AuthorProfile = self.ext_pkg.author_profile
        # Capture optional fields used by JPC manifests
        self.Edited = getattr(self.ext_pkg, 'edited', None)

        self.GitURL = self.ext_pkg.url
        self.URL = self.ext_pkg.website

        self.Installed = self.locale.get_locale_string('Extension.Installed') if self.ext_pkg.is_installed\
            else self.locale.get_locale_string('Extension.NotInstalled')

        # setting the disabled/enabled pretty name
        if self.ext_pkg.is_installed:
            self.Status = self.locale.get_locale_string('Extension.Enabled') if not self.ext_pkg.config.disabled\
                else self.locale.get_locale_string('Extension.Disabled')

            if self.ext_pkg.version:
                self.Version = self.ext_pkg.version[:7]
        else:
            self.Status = self.Version = '--'

    def searchable_values(self):
        return ' '.join([self.Type, self.Name, self.Desciption,
                         self.Author, self.Status])


class InstallPackageMenuItem(framework.Controls.MenuItem):
    """Context menu item for package installation destinations

    Instances of this class will be set to the possible directory paths
    that are appropriate to install extensions in. This includes pyRevit
    default extension folder and all other extension folders set by the
    user. When installing an extension, user can select the destination
    from the destinations menu which contains instances of this class.

    Attributes:
        InstallPackageMenuItem.install_path (str): Destination address

    """

    install_path = ''


class ExtensionsWindow(forms.WPFWindow):
    """Extension window managing installation and removal of extensions
    """

    def __init__(self, xaml_file_name):
        forms.WPFWindow.__init__(self, xaml_file_name)
        self._setup_ext_dirs_ui(user_config.get_thirdparty_ext_root_dirs())
        self._setup_ext_pkg_ui(extpkgs.get_ext_packages())

    @staticmethod
    def _is_valid_url(url):
        """Validate URL or file URI/path.

        Accepts:
        - http:// or https:// URLs
        - file:// URIs
        - Absolute existing file paths on disk
        """
        try:
            if not url:
                return False
            # Normalize URL by removing hidden characters and trimming
            try:
                # Remove BOM and zero-width spaces
                url = url.replace(u"\ufeff", u"").replace(u"\u200b", u"")
            except Exception:
                pass
            url = url.strip()
            lurl = url.lower()
            if lurl.startswith('http://') or lurl.startswith('https://'):
                return True
            if lurl.startswith('file://'):
                return True
            # Windows absolute path (e.g., C:\...)
            if os.path.isabs(url) and os.path.exists(url):
                return True
            return False
        except Exception:  # pylint: disable=broad-except
            return False

    @staticmethod
    def _to_file_uri(path_str):
        try:
            if not path_str:
                return None
            abs_path = os.path.abspath(path_str)
            # Normalize backslashes for URI
            return 'file:///' + abs_path.replace('\\', '/')
        except Exception:  # pylint: disable=broad-except
            return None

    @staticmethod
    def _normalize_url(url):
        """Return a cleaned URL string or empty string if unusable.

        - Strips whitespace, BOM (\ufeff), and zero-width spaces (\u200b)
        - If string looks like a bare domain without scheme, prepend https://
        - Leaves file:// URIs as-is
        """
        if not url:
            return ''
        try:
            s = str(url)
        except Exception:
            return ''
        try:
            # Strip common invisible characters that can break parsing
            for ch in (u"\ufeff",  # BOM
                       u"\u200b",  # zero width space
                       u"\u200e",  # LRM
                       u"\u200f",  # RLM
                       u"\u202a",  # LRE
                       u"\u202b",  # RLE
                       u"\u202c",  # PDF
                       u"\u202d",  # LRO
                       u"\u202e",  # RLO
                       u"\u2066",  # LRI
                       u"\u2067",  # RLI
                       u"\u2068",  # FSI
                       u"\u2069",  # PDI
                       u"\u00a0"   # NBSP
                      ):
                s = s.replace(ch, u"")
        except Exception:
            pass
        s = s.strip()
        if not s:
            return ''
        ls = s.lower()
        if ls.startswith('http://') or ls.startswith('https://') or ls.startswith('file://'):
            return s
        # Heuristic: if contains a dot and no scheme, treat as domain
        if '://' not in s and '.' in s and ' ' not in s:
            return 'https://' + s
        return s

    def _get_local_docs_url(self):
        """Try to find a local docs HTML file and return as file URI.

        Prefers JPCVega/docs/directories.html under the workspace root.
        Falls back to the first HTML file under JPCVega/docs if directories.html
        isn't found.
        """
        try:
            # Start from this script directory and walk up towards workspace root
            here = os.path.dirname(__file__) if '__file__' in globals() else None
            if not here:
                # Fallback to using the bundle path if available
                try:
                    bundle = script.get_bundle()
                    here = getattr(bundle, 'path', None) or getattr(bundle, 'dirname', None)
                except Exception:  # pylint: disable=broad-except
                    here = None
            if not here:
                return None

            # Walk up until we find a JPCVega/docs directory (max 8 levels)
            root = here
            docs_root = None
            for _ in range(8):
                candidate = os.path.join(root, 'JPCVega', 'docs')
                if os.path.isdir(candidate):
                    docs_root = candidate
                    break
                parent = os.path.dirname(root)
                if parent == root:
                    break
                root = parent
            if not docs_root:
                return None

            # Prefer directories.html if present
            preferred = os.path.join(docs_root, 'directories.html')
            if os.path.exists(preferred):
                return self._to_file_uri(preferred)

            # Otherwise, find any HTML file as a fallback
            for name in os.listdir(docs_root):
                if name.lower().endswith('.html'):
                    return self._to_file_uri(os.path.join(docs_root, name))
        except Exception:  # pylint: disable=broad-except
            return None
        return None

    def _safe_set_link(self, hyperlink_ctrl, text_ctrl, url, label_text=None):
        """Safely set hyperlink NavigateUri for valid URLs or local files.

        - hyperlink_ctrl: the WPF Hyperlink control (has NavigateUri)
        - text_ctrl: a TextBlock showing the URL or label
        - url: candidate URL string (http/https/file URI or absolute file path)
        - label_text: optional text to display instead of raw URL
        """
        if not url:
            text_ctrl.Text = ''
            return False
        # Convert absolute file paths to file URI
        if os.path.isabs(url) and os.path.exists(url):
            url = self._to_file_uri(url)
        # Normalize URL string
        url = self._normalize_url(url)
        if not url:
            text_ctrl.Text = ''
            try:
                # Clear NavigateUri if possible to avoid stale links
                hyperlink_ctrl.NavigateUri = None
            except Exception:
                pass
            return False
        if self._is_valid_url(url):
            try:
                hyperlink_ctrl.NavigateUri = framework.Uri(url)
                if label_text is not None:
                    text_ctrl.Text = label_text
                else:
                    text_ctrl.Text = url
                return True
            except Exception:  # pylint: disable=broad-except
                pass
        # Invalid URL: clear text to avoid clickable bad link
        text_ctrl.Text = ''
        try:
            hyperlink_ctrl.NavigateUri = None
        except Exception:
            pass
        return False

    # ------------------------------------------------------------------
    # Hyperlink click handler (wired in XAML via Click="handle_url_click")
    # ------------------------------------------------------------------
    def handle_url_click(self, sender, args):
        """Open hyperlink targets in the default browser with fallbacks."""
        try:
            url = None
            try:
                # sender is a Hyperlink; NavigateUri may be a System.Uri
                nav = getattr(sender, 'NavigateUri', None)
                if nav:
                    url = str(nav)
            except Exception:  # pylint: disable=broad-except
                url = None

            if url and self._is_valid_url(url):
                try:
                    if hasattr(coreutils, 'open_url_in_browser'):
                        coreutils.open_url_in_browser(url)
                    else:
                        import webbrowser  # local import for safety
                        webbrowser.open(url)
                except Exception as ex:  # pylint: disable=broad-except
                    logger.warn('Failed to open URL: %s | %s', url, ex)
        finally:
            try:
                # Mark handled if available
                if hasattr(args, 'Handled'):
                    args.Handled = True
            except Exception:  # pylint: disable=broad-except
                pass

    @property
    def selected_pkg(self):
        """
        Returns the currently selected ExtensionPackageListItem in
        the extension packages list

        Returns:
            ExtensionPackageListItem:
        """
        if len(list(self.extpkgs_lb.SelectedItems)) == 1:
            return self.extpkgs_lb.SelectedItem

    @property
    def selected_pkgs(self):
        """
        Returns all the currently selected ExtensionPackageListItem in
        the extension packages list

        Returns:
            list[ExtensionPackageListItem]:
        """
        return self.extpkgs_lb.SelectedItems

    def _setup_ext_dirs_ui(self, ext_dirs_list):
        """Creates the installation destination context menu. Creates a menu
        item for each directory address provided in ext_dirs_list

        Args:
            ext_dirs_list (list): List of destination directories

        """

        #pylint: disable=E1101,W0201
        for ext_dir in ext_dirs_list:
            ext_dir_install_menu_item = InstallPackageMenuItem()
            ext_dir_install_menu_item.install_path = ext_dir
            ext_dir_install_menu_item.Header = \
                self.get_locale_string("Extension.InstallPath").format(ext_dir)
            ext_dir_install_menu_item.Click += self.install_ext_pkg
            self.ext_install_b.ContextMenu.AddChild(ext_dir_install_menu_item)

    def _setup_ext_pkg_ui(self, ext_pkgs_list):
        """Creates a list of initialized ExtensionPackageListItem objects,
        one for each extension package object in ext_pkgs_list

        Args:
            ext_pkgs_list (list): List of extension packages

        """

        self._exts_list = []
        for plugin_ext in ext_pkgs_list:
            self._exts_list.append(ExtensionPackageListItem(self, plugin_ext))

        self.extpkgs_lb.ItemsSource = \
            sorted(self._exts_list, key=lambda x: x.Builtin, reverse=True)
        self.extpkgs_lb.SelectedIndex = 0

    def _update_ext_info_panel(self, ext_pkg_item):
        """Updated the extension information panel based on the info
        provided by the ext_pkg_item

        Args:
            ext_pkg_item: Extension package to display info for

        """

        # Update the name
        self.ext_name_l.Content = ext_pkg_item.Name
        self.ext_desc_l.Text = '{}  '.format(ext_pkg_item.Desciption)

        # Update the description and web link
        # Prefer local docs (file://) if available, else fall back to metadata website URL
        docs_url = self._get_local_docs_url()
        if docs_url:
            if not self._safe_set_link(self.ext_gitlink_hl,
                                       self.ext_gitlink_t,
                                       docs_url,
                                       label_text='(Local Docs)'):
                logger.warn('Invalid local docs URL: %s', docs_url)
        elif ext_pkg_item.URL:
            if not self._safe_set_link(self.ext_gitlink_hl,
                                       self.ext_gitlink_t,
                                       ext_pkg_item.URL,
                                       label_text='({})'.format(ext_pkg_item.URL)):
                logger.warn('Invalid extension website URL: %s', ext_pkg_item.URL)
        else:
            self.ext_gitlink_t.Text = ''

        # Update Organization / Developed-by label and profile link
        # For JPC extensions, prefer showing Organization and Edited fields
        is_jpc = False
        try:
            name_lower = (ext_pkg_item.Name or '').lower()
            is_jpc = name_lower.startswith('jpc ')
        except Exception:
            is_jpc = False

        if is_jpc and ext_pkg_item.Author:
            # Change the label to "Organization:"
            try:
                self.ext_orglabel_tb.Text = 'Organization: '
            except Exception:
                pass
            # Show organization and link to profile
            self.ext_author_t.Text = ext_pkg_item.Author
            self.ext_author_nolink_t.Text = ext_pkg_item.Author
            if ext_pkg_item.AuthorProfile:
                if self._safe_set_link(self.ext_authorlink_hl,
                                       self.ext_author_t,
                                       ext_pkg_item.AuthorProfile,
                                       label_text=self.ext_author_t.Text):
                    self.show_element(self.ext_author_t)
                    self.hide_element(self.ext_author_nolink_t)
                else:
                    # On invalid link, still show org as plain text (no link)
                    self.hide_element(self.ext_author_t)
                    self.show_element(self.ext_author_nolink_t)
            else:
                # No profile provided; show org as plain text
                self.hide_element(self.ext_author_t)
                self.show_element(self.ext_author_nolink_t)

            # Show Edited line if present
            if ext_pkg_item.Edited:
                try:
                    self.ext_edited_text_run.Text = ext_pkg_item.Edited
                    self.show_element(self.ext_edited_tb)
                except Exception:
                    pass
            else:
                self.hide_element(self.ext_edited_tb)
        else:
            # Default behavior: Developed by
            try:
                # Reset label to the localized default if available
                self.ext_orglabel_tb.Text = self.get_locale_string('ExtensionInfo.DevelopedByLink')
            except Exception:
                pass
            if ext_pkg_item.Author:
                self.ext_author_t.Text = ext_pkg_item.Author
                self.ext_author_nolink_t.Text = ext_pkg_item.Author
                if ext_pkg_item.AuthorProfile:
                    if self._safe_set_link(self.ext_authorlink_hl,
                                           self.ext_author_t,
                                           ext_pkg_item.AuthorProfile,
                                           label_text=self.ext_author_t.Text):
                        self.show_element(self.ext_author_t)
                        self.hide_element(self.ext_author_nolink_t)
                    else:
                        logger.warn('Invalid author profile URL: %s', ext_pkg_item.AuthorProfile)
                        self.hide_element(self.ext_author_t)
                        self.show_element(self.ext_author_nolink_t)
                else:
                    self.hide_element(self.ext_author_t)
                    self.show_element(self.ext_author_nolink_t)
            else:
                self.ext_author_t.Text = ''
            # Hide Edited for non-JPC or when not provided
            self.hide_element(self.ext_edited_tb)

        # Update the repo link
        if ext_pkg_item.GitURL:
            if not self._safe_set_link(self.ext_repolink_hl,
                                       self.ext_repolink_t,
                                       ext_pkg_item.GitURL):
                logger.warn('Invalid repository URL: %s', ext_pkg_item.GitURL)
        else:
            self.ext_repolink_t.Text = ''

        # Update Installed folder info
        if ext_pkg_item.ext_pkg.is_installed:
            self.show_element(self.ext_installed_l)
            self.ext_installed_l.Content = \
                self.get_locale_string("Extension.InstalledPath") \
                .format(ext_pkg_item.ext_pkg.is_installed)
        else:
            self.hide_element(self.ext_installed_l)

        # Update dependencies
        if ext_pkg_item.ext_pkg.dependencies:
            self.show_element(self.ext_dependencies_l)
            self.ext_dependencies_l.Content = \
                self.get_locale_string("Extension.Dependencies") + '\n' + \
                ', '.join(ext_pkg_item.ext_pkg.dependencies)
        else:
            self.hide_element(self.ext_dependencies_l)

    def _update_toggle_button(self, enable=True, multiple=False):
        self.show_element(self.ext_toggle_b)
        if enable:
            self.ext_toggle_b.Content = \
                self.ext_toggle_b.Content = self.get_locale_string("Buttons.ToggleButton.Enable")
        else:
            self.ext_toggle_b.Content = \
                self.ext_toggle_b.Content = self.get_locale_string("Buttons.ToggleButton.Disable")

        if multiple:
            self.ext_toggle_b.Content = \
                self.ext_toggle_b.Content = \
                    re.sub("Extensions*",
                           "Extensions",
                           self.ext_toggle_b.Content)
        else:
            self.ext_toggle_b.Content = \
                self.ext_toggle_b.Content.replace('Extensions', 'Extension')

    def _update_ext_action_buttons(self, ext_pkg_items):
        """Updates the status of actions buttons depending on the status of
        the provided ext_pkg_item. e.g. disable the Install button if the
        package is already installed.

        Args:
            ext_pkg_items: Extension packages to update the action buttons
        """
        if len(ext_pkg_items) == 1:
            ext_pkg_item = ext_pkg_items[0]
            if ext_pkg_item.ext_pkg.is_installed:
                # Action Button: Install
                self.hide_element(self.ext_install_b)

                # Action Button: Remove
                if ext_pkg_item.ext_pkg.builtin:
                    self.hide_element(self.ext_remove_b)
                else:
                    self.show_element(self.ext_remove_b)

                # Action Button: Toggle (Enable / Disable)
                self._update_toggle_button(
                    enable=ext_pkg_item.ext_pkg.config.disabled
                )
            else:
                self.show_element(self.ext_install_b)
                self.hide_element(self.ext_toggle_b, self.ext_remove_b)
        elif len(ext_pkg_items) > 1:
            self.hide_element(self.ext_update_b)
            self.hide_element(self.ext_install_b)
            self.hide_element(self.ext_remove_b)
            # hide the button if includes any cli extensions
            if any([not x.ext_pkg.is_installed for x in ext_pkg_items]):
                self.hide_element(self.ext_toggle_b)
            else:
                all_disabled = \
                    [x.ext_pkg.config.disabled for x in ext_pkg_items]
                if all(all_disabled):
                    self._update_toggle_button(enable=True, multiple=True)
                    return

                all_enabled = \
                    [not x.ext_pkg.config.disabled for x in ext_pkg_items]
                if all(all_enabled):
                    self._update_toggle_button(enable=False, multiple=True)
                    return
                # hide the button if mixed enabled and disabled
                self.hide_element(self.ext_toggle_b)

    def _update_ext_settings_panel(self, ext_pkg_item):
        """Updates the package settings panel based on the provided
        package in ext_pkg_item

        Args:
            ext_pkg_item: Extension package to update the settings ui

        """

        if ext_pkg_item.Builtin:
            self.hide_element(self.extCredentials)
            self.hide_element(self.ext_update_b)
        else:
            self.show_element(self.extCredentials)
            self.show_element(self.ext_update_b)
            try:
                # Is package using a private git repo?
                self.privaterepo_cb.IsChecked = \
                    ext_pkg_item.ext_pkg.config.private_repo
                self.privaterepo_cb.UpdateLayout()

                # Set current username and pass for the private repo
                self.repousername_tb.Text = ext_pkg_item.ext_pkg.config.username
                self.repopassword_pb.Password = ext_pkg_item.ext_pkg.config.password
            except Exception:
                self.privaterepo_cb.IsChecked = False
                self.repopassword_pb.Password = self.repousername_tb.Text = ''

    def _list_options(self, option_filter=None):
        if option_filter:
            option_filter = option_filter.lower()
            self.extpkgs_lb.ItemsSource = \
                [x for x in self._exts_list
                 if option_filter in x.searchable_values().lower()]
        else:
            self.extpkgs_lb.ItemsSource = self._exts_list

    def search_txt_changed(self, sender, args):
        if self.search_tb.Text == '':
            self.hide_element(self.clrsearch_b)
        else:
            self.show_element(self.clrsearch_b)

        self._list_options(option_filter=self.search_tb.Text.lower())

    def clear_search(self, sender, args):
        self.search_tb.Text = ' '
        self.search_tb.Clear()
        self.extpkgs_lb.ItemsSource = self._exts_list

    def update_ext_info(self, sender, args):
        """Callback for updating info panel on package selection change
        """
        try:
            if self.selected_pkg:
                self.show_element(self.ext_infostack)
                self.show_element(self.ext_infopanel)
                self._update_ext_info_panel(self.selected_pkg)
                self._update_ext_action_buttons([self.selected_pkg])
                self._update_ext_settings_panel(self.selected_pkg)
            elif self.selected_pkgs:
                self.hide_element(self.ext_infostack)
                self.hide_element(self.extCredentials)
                self._update_ext_action_buttons(self.selected_pkgs)
            else:
                self.hide_element(self.ext_infopanel)
        except Exception as ex:  # pylint: disable=broad-except
            # Prevent bad metadata from crashing the entire window on load
            logger.warn('Error updating extension info panel: %s', ex)

    def handle_private_repo(self, sender, args):
        """Callback for updating private status of a package
        """
        if self.privaterepo_cb.IsChecked:
            self.accountcreds_dp.IsEnabled = True
        else:
            self.accountcreds_dp.IsEnabled = False

    def handle_install_button_popup(self, sender, args):
        """Callback for Install package destination context menu

        This callback method will popup a menu with a list of install
        destinations, when the install button is clicked.
        """
        sender.ContextMenu.IsEnabled = True
        sender.ContextMenu.PlacementTarget = sender
        sender.ContextMenu.Placement = \
            framework.Controls.Primitives.PlacementMode.Bottom
        sender.ContextMenu.IsOpen = True

    def save_pkg_settings(self, sender, args):
        """Reads package configuration from UI and saves to package config
        """

        try:
            self.selected_pkg.ext_pkg.config.private_repo = \
                self.privaterepo_cb.IsChecked
            self.selected_pkg.ext_pkg.config.username = \
                self.repousername_tb.Text
            self.selected_pkg.ext_pkg.config.password = \
                self.repopassword_pb.Password
            user_config.save_changes()
            self.Close()
        except Exception as pkg_sett_save_err:
            logger.error('Error saving extension package settings.'
                         ' | {}'.format(pkg_sett_save_err))

    def install_ext_pkg(self, sender, args):
        """Installs the selected extension, then reloads pyRevit
        """

        try:
            extpkgs.install(self.selected_pkg.ext_pkg,
                            sender.install_path)
            self.Close()
            call_reload()
        except Exception as pkg_install_err:
            logger.error('Error installing package.'
                         ' | {}'.format(pkg_install_err))
            self.Close()

    def toggle_ext_pkg(self, sender, args):
        """Enables/Disables the selected exension, then reloads pyRevit
        """
        if self.selected_pkg:
            self.selected_pkg.ext_pkg.toggle_package()
        elif self.selected_pkgs:
            for pkg in self.selected_pkgs:
                pkg.ext_pkg.toggle_package()
        self.Close()
        call_reload()

    def remove_ext_pkg(self, sender, args):
        """Removes the selected exension, then reloads pyRevit
        """

        try:
            extpkgs.remove(self.selected_pkg.ext_pkg)
            self.Close()
            call_reload()
        except Exception as pkg_remove_err:
            logger.error('Error removing package. | {}'.format(pkg_remove_err))


def open_ext_dirs_in_explorer(ext_dirs_list):
    """Opens each folder provided by ext_dirs_list in window explorer.

    Args:
        ext_dirs_list (list): List of directories to be opened in explorer

    """

    for ext_dir in ext_dirs_list:
        coreutils.open_folder_in_explorer(ext_dir)


def call_reload():
    # Use direct reload to avoid relying on missing/renamed core reload command id
    from pyrevit.loader.sessionmgr import reload_pyrevit  # pylint: disable=import-outside-toplevel
    reload_pyrevit()


# decide if the settings should load or not
def __selfinit__(script_cmp, ui_button_cmp, __rvt__):
    # do not load the tool if user should not config
    if not user_config.user_can_extend:
        return False

# handles tool click in Revit interface:
# if Shift-Click on the tool, opens the extension package destinations in
# windows explorer
# otherwise, will show the Extension manager user interface
if __name__ == '__main__':
    if __shiftclick__:  #pylint: disable=E0602
        open_ext_dirs_in_explorer(user_config.get_ext_root_dirs())
    else:
        ExtensionsWindow('ExtensionsWindow.xaml').show_dialog()
