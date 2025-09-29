# Deployment Test Log

## Test Environment

- Date: [Current Date]
- Windows Version: Windows 10
- PowerShell Version: 5.1
- Test Machine: VM-WIN10-TEST01

## Error Log

### Error 1: PowerShell Execution Policy

**Error Message:**

```powershell
File C:\Users\antonion\Desktop\00_Deployment Stack\deploy-JPCtools-AI.ps1 cannot be loaded because running scripts is disabled on this system.
CategoryInfo: SecurityError: (:) [], ParentContainsErrorRecordException
FullyQualifiedErrorId: UnauthorizedAccess
```

**Root Cause:**

- PowerShell's default execution policy prevents running unsigned scripts
- Current execution policy is likely set to "Restricted"

**Solution:**

1. Temporary bypass (per session):

   ```powershell
   PowerShell -NoProfile -ExecutionPolicy Bypass -File "deploy-JPCtools-AI.ps1"
   ```

2. Permanent solution (requires admin):

   ```powershell
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
   ```

**Prevention:**

- Update deployment batch file to include ExecutionPolicy bypass
- Add documentation to prerequisites section about execution policy requirements
- Consider signing the PowerShell scripts

### Error 2: Revit 2025 Load Error

**Error Message:**

```plaintext
PyRevitLoader - Error Loading pyRevit

System.TypeLoadException: Could not load type
'System.Runtime.Remoting.RemotingServices' from assembly
'mscorlib, Version=4.0.0.0, Culture=neutral,
PublicKeyToken=b77a5c561934e089'.
...
```

**Root Cause:**

- Compatibility issue with Revit 2025 and pyRevit loader.

**Solution:**

- Update pyRevit CLI to the latest version supporting Revit 2025.
- Ensure all dependencies are compatible with Revit 2025.

## Test Status Checklist

- [x] Error 1: PowerShell Execution Policy (RESOLVED)
- [ ] Network Path Resolution
- [ ] Dependency Installation
- [ ] pyRevit Core Installation
- [ ] Extension Deployment

## Notes

- Consider creating a pre-flight check script to verify execution policy
- Document all required permissions in prerequisites
