const fs=require('fs'),vm=require('vm'),assert=require('assert');
let submit,payload,removed=0,failed=false;
const button={disabled:false,remove(){removed++}},input={remove(){removed++}},message={textContent:'',replaceChildren(...children){this.children=children}};
const form={dataset:{},action:'http://localhost/api/newsletter.php',querySelector:s=>s==='button'?button:message,querySelectorAll:()=>[input,button],addEventListener:(event,fn)=>{assert.equal(event,'submit');submit=fn}};
const context=vm.createContext({URLSearchParams,FormData:class{*[Symbol.iterator](){yield ['email','reader@example.invalid']}},document:{addEventListener(){},createElement(){return {setAttribute(){}}},createTextNode:text=>({text})},fetch:async(url,options)=>{payload={url,body:options.body.toString()};return {ok:!failed,json:async()=>failed?{error:'Попробуйте позже'}:{ok:true}}}});
vm.runInContext(fs.readFileSync('dist/home.js','utf8'),context);
context.form=form;vm.runInContext('wireNewsletterForm(form)',context);
(async()=>{
 failed=true;await submit({preventDefault(){}});
 assert.equal(message.textContent,'Попробуйте позже');assert.equal(button.disabled,false);assert.equal(removed,0);
 failed=false;await submit({preventDefault(){}});
 assert.equal(payload.body,'email=reader%40example.invalid');assert.equal(removed,2);assert.equal(button.disabled,false);
 assert(message.children.some(c=>c.text?.includes('Спасибо за подписку')));
 console.log('PASS: newsletter sends the entered address, preserves the form on error and confirms success');
})().catch(error=>{console.error(error);process.exitCode=1});
