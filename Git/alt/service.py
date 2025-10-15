<service>
  <id>AVSMeldescheinService</id>
  <name>AVS Meldeschein Management System</name>
  <description>Verwaltet Meldescheinnummern für Thermeneintritte</description>
  <executable>C:\Path\to\Python\python.exe</executable>
  <arguments>-m waitress --port=5000 --host=0.0.0.0 app:app</arguments>
  <workingdirectory>C:\Services\AVSMeldeschein</workingdirectory>
  <logpath>C:\Services\AVSMeldeschein\logs</logpath>
  <log mode="roll-by-size">
    <sizeThreshold>10240</sizeThreshold>
    <keepFiles>8</keepFiles>
  </log>
  <startmode>Automatic</startmode>
  <stopexecutable>C:\Windows\System32\taskkill.exe</stopexecutable>
  <stoparguments>/F /IM python.exe</stoparguments>
  <onfailure action="restart" delay="10 sec"/>
  <onfailure action="restart" delay="20 sec"/>
  <onfailure action="restart" delay="30 sec"/>
  <resetfailure>1 hour</resetfailure>
</service>