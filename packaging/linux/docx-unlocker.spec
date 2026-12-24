Name:           docx-unlocker
Version:        @VERSION@
Release:        1
Summary:        Remove document protection from DOCX files
License:        MIT
URL:            https://github.com/PavlenkoEvgeniy/python-word-docx-protection-removal
BuildArch:      %{_arch}

# The PyInstaller one-file payload follows the ELF image; stripping it could
# damage the archive, so skip the post-install strip and byte-compile steps.
%global __os_install_post %{nil}

%description
DOCX Unlocker removes the documentProtection element from DOCX XML parts
and saves unprotected copies to the chosen output folder.
The application is a self-contained PyInstaller build.

%install
install -Dm755 %{_sourcedir}/DocxUnlocker %{buildroot}%{_bindir}/docx-unlocker
install -Dm644 %{_sourcedir}/docx-unlocker.desktop %{buildroot}%{_datadir}/applications/docx-unlocker.desktop
install -Dm644 %{_sourcedir}/docx-unlocker.png %{buildroot}%{_datadir}/icons/hicolor/256x256/apps/docx-unlocker.png

%files
%{_bindir}/docx-unlocker
%{_datadir}/applications/docx-unlocker.desktop
%{_datadir}/icons/hicolor/256x256/apps/docx-unlocker.png
