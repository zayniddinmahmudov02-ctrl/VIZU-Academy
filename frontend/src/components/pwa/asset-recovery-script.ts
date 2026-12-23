/** Inline script for <head> (src/app/layout.tsx): a first visit has no service worker yet, so a build file (/_next/static/*.js, *.css) that fails at the network level
 * is asked for again, up to three times. Some networks and antivirus HTTPS scanners drop a share of HTTP/2 requests; the page then stayed half loaded and unstyled.
 * Plain ES5, no dependencies, never throws into the page. Unit-tested in tests/unit/asset-recovery.test.mjs. */
export const ASSET_RECOVERY_SCRIPT = `(function(){try{
var tries={},delays=[200,700,1600],prefix=location.origin+"/_next/static/";
window.addEventListener("error",function(e){try{
var el=e.target;if(!el||!el.tagName)return;
var tag=el.tagName,url=tag==="SCRIPT"?el.src:(tag==="LINK"&&el.rel==="stylesheet"?el.href:"");
if(!url||url.indexOf(prefix)!==0)return;
var key=url.split("?")[0],n=tries[key]||0;if(n>=delays.length)return;tries[key]=n+1;
setTimeout(function(){try{
var copy=document.createElement(tag),next=key+"?r="+(n+1);
if(tag==="SCRIPT"){copy.src=next;copy.async=true;}else{copy.rel="stylesheet";copy.href=next;}
if(el.crossOrigin)copy.crossOrigin=el.crossOrigin;
(document.head||document.documentElement).appendChild(copy);
}catch(_){}},delays[n]);
}catch(_){}},true);
}catch(_){}})();`;
