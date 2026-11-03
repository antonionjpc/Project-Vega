# -*- coding: utf-8 -*-
#pylint: disable=E0401,E0602,W0703,W0613,C0103
import sys
import io
import json
import os

from pyrevit import versionmgr
from pyrevit.versionmgr import urls
from pyrevit.versionmgr import about
from pyrevit import forms
from pyrevit import script
from pyrevit.userconfig import user_config


logger = script.get_logger()


def get_vega_version(bundle_dir):
    extensions_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(bundle_dir))))
    metadata_path = os.path.join(extensions_dir, 'JPC Vega.extension', 'extension.json')
    with io.open(metadata_path, 'r', encoding='utf-8') as metadata_file:
        version = json.load(metadata_file).get('version')
    if not version or not isinstance(version, str if sys.version_info[0] >= 3 else basestring):
        raise ValueError('Missing Vega product version in {}'.format(metadata_path))
    return version


class AboutWindow(forms.WPFWindow):
    def __init__(self, xaml_file_name):
        forms.WPFWindow.__init__(self, xaml_file_name)

        # Try to show JPC Vega logo as early as possible; fallback remains visible by default
        try:
            # Prefer bundle helper to locate files next to XAML/script
            logo_path = None
            try:
                logo_path = script.get_bundle_file('jpc_vega_logo.png')
            except Exception:
                pass
            if not logo_path:
                bundle = script.get_bundle()
                base_dir = getattr(bundle, 'path', None) or getattr(bundle, 'dirname', None)
                if base_dir:
                    lp = os.path.join(base_dir, 'jpc_vega_logo.png')
                    logo_path = lp if os.path.exists(lp) else None

            if logo_path:
                from System import Uri, UriKind
                from System.Windows.Media.Imaging import BitmapImage, BitmapCacheOption
                from System.Windows import Visibility as WpfVisibility
                try:
                    bmp = BitmapImage()
                    bmp.BeginInit()
                    bmp.CacheOption = BitmapCacheOption.OnLoad
                    # Use file URI to avoid ambiguity with Windows paths
                    file_uri = 'file:///' + logo_path.replace('\\', '/')
                    bmp.UriSource = Uri(file_uri, UriKind.Absolute)
                    bmp.EndInit()
                    try:
                        bmp.Freeze()
                    except Exception:
                        pass
                    self.jpc_logo_img.Source = bmp
                    self.jpc_logo_img.Visibility = WpfVisibility.Visible
                    self.pyrevit_logo_cc.Visibility = WpfVisibility.Collapsed
                    logger.debug('Loaded JPC Vega logo from %s', logo_path)
                except Exception as load_ex:
                    logger.debug('Failed to load JPC Vega logo: %s', load_ex)
        except Exception as ex:
            logger.debug('Early logo load skipped: %s', ex)

        pyrvtabout = about.get_pyrevit_about()

        pyrvt_ver = versionmgr.get_pyrevit_version()
        nice_version = 'v{}'.format(pyrvt_ver.get_formatted())
        short_version = \
            ' v{}'.format(pyrvt_ver.get_formatted(strict=True))

        self.branch_name = self.deployname = None
        # check to see if git repo is valid
        try:
            pyrvt_repo = versionmgr.get_pyrevit_repo()
            self.branch_name = pyrvt_repo.branch
            self.show_element(self.git_commit)
            self.show_element(self.git_branch)
        except Exception as getbranch_ex:
            logger.debug('Error getting branch: %s', getbranch_ex)
            # other wise try to get deployment name
            attachment = user_config.get_current_attachment()
            if attachment:
                try:
                    self.deployname = attachment.Clone.Deployment.Name
                    self.show_element(self.repo_deploy)
                except Exception as getdepl_ex:
                    logger.debug('Error getting depoyment: %s', getdepl_ex)

        # get cli version (optional; hide if not available)
        try:
            pyrvt_cli_version = 'v' + versionmgr.get_pyrevit_cli_version()
            self.show_element(self.cli_info)
            self.cliversion.Text = pyrvt_cli_version
        except Exception as ex:
            logger.debug('CLI version not available: %s', ex)
            try:
                self.hide_element(self.cli_info)
            except Exception:
                pass

        self.short_version_info.Text = short_version
        self.pyrevit_subtitle.Text = pyrvtabout.subtitle
        self.version.Text = nice_version
        self.pyrevit_branch.Text = self.branch_name
        self.pyrevit_deploy.Text = '{} deployment'.format(self.deployname)
        cpyver = user_config.get_active_cpython_engine()
        if cpyver:
            self.pyrevit_engine.Text = \
                self.get_locale_string("pyRevit.Engine")\
                    .format(sys.version.split('(')[0].strip(),
                            '.'.join(list(str(cpyver.Version))))

        cached_engine = globals().get('__cachedengine__', None)
        if cached_engine:
            self.pyrevit_rmode.Text = self.get_locale_string("pyRevit.RocketMode.Enabled")
        else:
            self.pyrevit_rmode.Text = self.get_locale_string("pyRevit.RocketMode.Disabled")

        if not cached_engine:
            self.hide_element(self.rmode_icon)

        self.madein_tb.Text = 'in {}'.format(pyrvtabout.madein)
        self.copyright_tb.Text = pyrvtabout.copyright

        # Populate Vega-specific info (clone name and version)
        try:
            # Clone/deployment name from current attachment
            attachment = user_config.get_current_attachment()
            clone_name = None
            if attachment:
                try:
                    clone_name = attachment.Clone.Name
                except Exception:
                    pass
            self.vega_clone_name.Text = 'Clone: {}'.format(clone_name or 'N/A')

            self.vega_version.Text = 'Version: {}'.format(
                get_vega_version(os.path.dirname(__file__))
            )
        except Exception as vex:
            logger.error('Could not read Vega product information: %s', vex)
            raise

        # Note: fallback remains visible if image didn't load above

    def opencredits(self, sender, args):
        script.open_url(urls.PYREVIT_CREDITS)

    def openwiki(self, sender, args):
        script.open_url(urls.PYREVIT_WIKI)

    def opentwitter(self, sender, args):
        script.open_url(urls.PYREVIT_TWITTER)

    def openblog(self, sender, args):
        script.open_url(urls.PYREVIT_BLOG)

    def opengithubrepopage(self, sender, args):
        script.open_url(urls.PYREVIT_GITHUB)

    def openyoutubechannel(self, sender, args):
        script.open_url(urls.PYREVIT_YOUTUBE)

    def opensupportpage(self, sender, args):
        script.open_url(urls.PYREVIT_SUPPORT)

    def opengithubcommits(self, sender, args):
        if self.branch_name:
            commits_url = \
                urls.PYREVIT_GITHUBBRANCH_COMMIT.format(branch=self.branch_name)
            script.open_url(commits_url)

    def opengithubbranch(self, sender, args):
        if self.branch_name:
            branch_url = \
                urls.PYREVIT_GITHUBBRANCH.format(branch=self.branch_name)
            script.open_url(branch_url)

    def openreleasenotes(self, sender, args):
        script.open_url(urls.PYREVIT_RELEASENOTES)

    def openkeybaseprofile(self, sender, args):
        script.open_url(urls.PROFILE_EIN)

    def openlicensepage(self, sender, args):
        script.open_url(urls.PYREVIT_LICENSE)

    def openvegarepo(self, sender, args):
        try:
            # Prefer Vega extension metadata url
            # Attempt to locate the Vega extension folder and read its extension.json
            import json, os
            # Base path: bundle directory -> up to extensions root
            bundle = script.get_bundle()
            base_dir = getattr(bundle, 'path', None) or getattr(bundle, 'dirname', None)
            vega_url = 'https://github.com/JPC-Architects/Project-Vega'
            if base_dir:
                # Heuristic: navigate to extensions/JPC Vega.extension/extension.json
                root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(base_dir))))
                candidate = os.path.join(root, 'JPC Vega.extension', 'extension.json')
                if os.path.exists(candidate):
                    try:
                        with open(candidate, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            vega_url = data.get('url') or vega_url
                    except Exception:
                        pass
            script.open_url(vega_url)
        except Exception as ex:
            logger.debug('Open Vega repo failed: %s', ex)

    def handleclick(self, sender, args):
        self.Close()


AboutWindow('AboutWindow.xaml').show_dialog()