#include <Python.h>
#include <mach-o/dyld.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
int main(int argc,char **argv){
 char raw[PATH_MAX],executable[PATH_MAX],contents[PATH_MAX],home[PATH_MAX],bootstrap[PATH_MAX];uint32_t size=sizeof(raw);
 if(_NSGetExecutablePath(raw,&size)||!realpath(raw,executable))return 111;
 snprintf(contents,sizeof(contents),"%s",executable);char *cut=strstr(contents,"/Contents/");if(!cut)return 112;cut[9]='\0';
 snprintf(home,sizeof(home),"%s/Frameworks/Python.framework/Versions/3.12",contents);
 snprintf(bootstrap,sizeof(bootstrap),"%s/Resources/bootstrap.pyc",contents);
 PyConfig config;PyConfig_InitPythonConfig(&config);config.parse_argv=0;config.use_environment=0;config.user_site_directory=0;config.site_import=0;config.write_bytecode=0;config.safe_path=1;
 PyStatus status=PyConfig_SetBytesString(&config,&config.home,home);if(PyStatus_Exception(status))goto failure;
 status=PyConfig_SetBytesString(&config,&config.executable,executable);if(PyStatus_Exception(status))goto failure;
 status=PyConfig_SetBytesString(&config,&config.program_name,executable);if(PyStatus_Exception(status))goto failure;
 status=PyConfig_SetBytesString(&config,&config.run_filename,bootstrap);if(PyStatus_Exception(status))goto failure;
 status=PyConfig_SetBytesArgv(&config,argc,argv);if(PyStatus_Exception(status))goto failure;
 status=Py_InitializeFromConfig(&config);if(PyStatus_Exception(status))goto failure;
 PyConfig_Clear(&config);return Py_RunMain();
 failure:PyConfig_Clear(&config);Py_ExitStatusException(status);return 113;
}
