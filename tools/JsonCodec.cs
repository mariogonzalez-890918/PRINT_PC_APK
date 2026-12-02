using System;
using System.Collections.Generic;
using System.IO;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;

// Preserve plain dictionaries/arrays expected by the launcher, without System.Web.Extensions.
sealed class JsonCodec {
    public int MaxJsonLength=8000000;
    public string Serialize(object value){string data=JsonConvert.SerializeObject(value,Formatting.None);if(data.Length>MaxJsonLength)throw new InvalidDataException("Respuesta JSON demasiado grande.");return data;}
    public T Deserialize<T>(string data){
        if(data==null||data.Length>MaxJsonLength)throw new InvalidDataException("Respuesta JSON no válida o demasiado grande.");
        using(var source=new StringReader(data))using(var reader=new JsonTextReader(source){MaxDepth=64,DateParseHandling=DateParseHandling.None}){
            var token=JToken.ReadFrom(reader);while(reader.Read())if(reader.TokenType!=JsonToken.Comment)throw new InvalidDataException("Contenido adicional en JSON.");
            return (T)Plain(token);
        }
    }
    static object Plain(JToken token){
        if(token.Type==JTokenType.Object){var values=new Dictionary<string,object>();foreach(var property in ((JObject)token).Properties())values.Add(property.Name,Plain(property.Value));return values;}
        if(token.Type==JTokenType.Array){var values=new List<object>();foreach(var item in (JArray)token)values.Add(Plain(item));return values.ToArray();}
        if(token.Type==JTokenType.Null)return null;
        if(token is JValue)return ((JValue)token).Value;
        throw new InvalidDataException("Valor JSON no compatible.");
    }
}
