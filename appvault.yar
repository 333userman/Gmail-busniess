rule AppVault_Suspicious_Script_Dropper_Indicators
{
 meta:
  description = "Conservative generic indicators; not a verdict by itself"
  author = "AppVault"
 strings:
  $s1 = "curl " ascii nocase
  $s2 = "wget " ascii nocase
  $s3 = "base64 -d" ascii nocase
  $s4 = "LaunchDaemons" ascii
 condition:
  3 of them
}
rule AppVault_Possible_Credential_Harvesting_Strings
{
 meta:
  description = "Potential credential harvesting strings; requires manual review"
  author = "AppVault"
 strings:
  $a = "password" ascii nocase
  $b = "Apple ID" ascii nocase
  $c = "session token" ascii nocase
  $d = "keychain" ascii nocase
 condition:
  3 of them
}
