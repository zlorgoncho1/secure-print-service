# Frontend Troubleshooting Guide

## Common Errors and Solutions

### Error: NG0908 - Zone.js Required

**Error Message:**
```
RuntimeError: NG0908: In this configuration Angular requires Zone.js
```

**Solution:**
✅ **FIXED** - Zone.js import added to `src/main.ts`

The issue was that Zone.js wasn't being imported. This has been fixed by adding:
```typescript
import 'zone.js';
```
at the top of `src/main.ts`.

**If error persists:**
1. Delete `node_modules/` folder
2. Run `npm install` again
3. Restart the dev server

---

### Error: npm install fails

**Symptoms:**
- Errors during `npm install`
- Missing dependencies
- Version conflicts

**Solutions:**

1. **Clear cache and reinstall:**
   ```bash
   rm -rf node_modules package-lock.json
   npm cache clean --force
   npm install
   ```

2. **Check Node.js version:**
   ```bash
   node --version  # Should be 18.x or higher
   ```

3. **Use specific npm version:**
   ```bash
   npm install -g npm@latest
   ```

---

### Error: Module not found

**Error Message:**
```
Error: Module not found: Error: Can't resolve 'zone.js'
```

**Solution:**
```bash
npm install zone.js
```

---

### Error: Cannot find module '@angular/...'

**Solution:**
```bash
# Reinstall Angular dependencies
npm install @angular/core @angular/common @angular/platform-browser
```

---

### Error: Port 4200 already in use

**Error Message:**
```
Port 4200 is already in use.
```

**Solutions:**

1. **Use different port:**
   ```bash
   ng serve --port 4300
   ```

2. **Kill process on port 4200:**
   ```bash
   # Windows
   netstat -ano | findstr :4200
   taskkill /PID <PID> /F

   # Linux/Mac
   lsof -ti:4200 | xargs kill -9
   ```

---

### Error: Service not accessible

**Error Message:**
```
Service non démarré. Assurez-vous que le service Secure Print est en cours d'exécution.
```

**Solutions:**

1. **Check backend is running:**
   ```bash
   # From project root
   python src/main.py
   ```

2. **Verify backend URL:**
   - Backend should be on `http://127.0.0.1:8765`
   - Check `src/environments/environment.ts`

3. **Test backend manually:**
   ```bash
   curl http://127.0.0.1:8765/health
   ```

---

### Error: CORS issues

**Error Message:**
```
Access to XMLHttpRequest blocked by CORS policy
```

**Solutions:**

1. **Backend already allows localhost** - No action needed
2. **If using different host**, update backend CORS settings

---

### Error: Token invalid (401)

**Symptoms:**
- Error 401 when printing
- "Token invalide ou expiré" message

**Solutions:**

1. **Disconnect and reconnect:**
   - Click "Se Déconnecter"
   - Click "Se Connecter"

2. **Clear localStorage:**
   ```javascript
   // In browser console (F12)
   localStorage.clear()
   ```

3. **Restart backend:**
   - Backend restart invalidates all tokens

---

### Error: TypeScript compilation errors

**Error Messages:**
```
TS2307: Cannot find module
TS2345: Argument of type ... is not assignable
```

**Solutions:**

1. **Check TypeScript version:**
   ```bash
   npm list typescript
   ```

2. **Reinstall TypeScript:**
   ```bash
   npm install typescript@~5.4.2
   ```

3. **Clean build:**
   ```bash
   rm -rf .angular
   ng serve
   ```

---

### Error: Build fails

**Solutions:**

1. **Clear Angular cache:**
   ```bash
   rm -rf .angular/cache
   ng build
   ```

2. **Check disk space:**
   - Ensure sufficient disk space

3. **Increase Node memory:**
   ```bash
   export NODE_OPTIONS="--max-old-space-size=4096"
   ng build
   ```

---

### Error: White screen / App not loading

**Symptoms:**
- Browser shows blank white page
- No errors in console

**Solutions:**

1. **Check browser console (F12):**
   - Look for JavaScript errors

2. **Clear browser cache:**
   - Hard refresh: Ctrl+Shift+R (Windows) or Cmd+Shift+R (Mac)

3. **Check app is bootstrapped:**
   - View page source, look for `<app-root>`

4. **Verify main.ts imports:**
   ```typescript
   import 'zone.js';  // Must be first
   ```

---

### Error: Slow compilation

**Symptoms:**
- `ng serve` takes very long
- Compilation after file changes is slow

**Solutions:**

1. **Use development configuration:**
   ```bash
   ng serve --configuration development
   ```

2. **Disable source maps:**
   - Edit `angular.json` → `development` → `"sourceMap": false`

3. **Increase Node memory:**
   ```bash
   export NODE_OPTIONS="--max-old-space-size=8192"
   ```

---

## General Debugging Tips

### 1. Check browser console (F12)
- Look for red errors
- Check network tab for failed requests

### 2. Check dev server terminal
- Look for compilation errors
- Check for warnings

### 3. Verify environment
```bash
node --version   # 18.x or higher
npm --version    # 9.x or higher
ng version       # Should show Angular CLI
```

### 4. Clean everything
```bash
# Nuclear option - clean everything and reinstall
rm -rf node_modules .angular package-lock.json
npm cache clean --force
npm install
ng serve
```

---

## Still Having Issues?

### Step-by-step verification:

1. ✅ **Node.js installed** (v18+)
   ```bash
   node --version
   ```

2. ✅ **Dependencies installed**
   ```bash
   cd frontend
   npm install
   ```

3. ✅ **Backend running**
   ```bash
   # In separate terminal
   python src/main.py
   ```

4. ✅ **Frontend starting**
   ```bash
   npm start
   ```

5. ✅ **Browser opened**
   - Navigate to http://localhost:4200

6. ✅ **Health check green**
   - Should show "Service en ligne"

---

## Quick Fixes Checklist

- [ ] Delete `node_modules/` and run `npm install`
- [ ] Clear Angular cache: `rm -rf .angular/cache`
- [ ] Restart dev server
- [ ] Clear browser cache (Ctrl+Shift+R)
- [ ] Check backend is running on port 8765
- [ ] Try different browser
- [ ] Check firewall/antivirus

---

## Getting Help

If none of these solutions work:

1. Check the main [README.md](./README.md)
2. Review backend logs for errors
3. Check browser console for specific error messages
4. Verify all files are present (31 files total)

---

## Recent Fixes Applied

### ✅ Zone.js Import (2025-01-XX)
- **Issue:** NG0908 error on startup
- **Fix:** Added `import 'zone.js'` to `src/main.ts`
- **Status:** Resolved
