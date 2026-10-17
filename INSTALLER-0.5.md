# Instalador 0.5

Reutiliza PyInstaller e Inno Setup da versão anterior. `tools/build_exe.py --installer` prepara o payload; `tools/collect_licenses.py` audita avisos; `tools/build_installer.py --candidate` gera o candidato em installer-output-test. A compilação sem --candidate exige auditoria concluída.

Configuração em installer/HorizonteDownloader.iss: PrivilegesRequired=lowest, LocalAppData, português brasileiro, menu Iniciar, atalho opcional, desinstalador e sem UninstallDelete. Dados do usuário ficam fora da pasta de instalação. Não há alteração de ACL ou proteção.

O teste de ciclo de instalação foi executado: exit 4, Erro 5 criando menu Iniciar e chave HKCU, seguido de rollback. Não se declara atalhos/reinstalação/desinstalação aprovados. Consulte RELEASE-0.5.md.
