$ErrorActionPreference='Stop'
Push-Location (Join-Path $PSScriptRoot '..\docs\diagrams')
try {
 foreach($name in 'core','er','architecture','normalization'){
  foreach($type in 'svg','pdf','png'){
   $opts=@('-i',"$name.mmd",'-o',"$name.$type",'-p','puppeteer-config.json','-b','white','-w','2600')
   if($type -eq 'pdf'){$opts+='--pdfFit'}
   if($type -eq 'png'){$opts+=@('-s','2')}
   & npx.cmd --yes '@mermaid-js/mermaid-cli@10.9.1' @opts
   if($LASTEXITCODE){throw "Diagram failed: $name.$type"}
  }
 }
}finally { Pop-Location }
